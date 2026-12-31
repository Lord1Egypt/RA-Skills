"""Create two disposable tenant identities and rehearse a physical restore."""
import json
import os
from pathlib import Path
import re
import secrets
import stat
import subprocess
import sys
import time


def require(ok, message):
    if not ok:
        raise SystemExit(message)


def wait(fetch, timeout=480):
    deadline = time.monotonic() + timeout
    while True:
        result = fetch()
        if result:
            return result
        require(time.monotonic() < deadline, 'Timeout. Inspect existing jobs before retrying.')
        time.sleep(8)


def destination(path, prefix):
    info = path.stat()
    require(stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid()
            and not info.st_mode & 0o077 and not path.is_symlink(), 'Private store file required')
    cfg = json.loads(path.read_text())
    require(re.fullmatch(r'https?://[a-zA-Z0-9.-]+(:[0-9]+)?', cfg['endpoint'])
            and re.fullmatch(r'[a-z0-9][a-z0-9.-]{2,62}', cfg['bucket'])
            and all(re.fullmatch(r'[a-zA-Z0-9_.-]+', cfg[k]) for k in ('access_id', 'access_key')),
            'Unsupported S3 endpoint, bucket or credential characters')
    return ('s3://{bucket}/' + prefix + '/%s?host={endpoint}&access_id={access_id}'
            '&access_key={access_key}&addressing_model=path_style').format(**cfg)


def drill(port, root, store):
    os.umask(0o077)
    token = secrets.token_hex(4)
    source, target = 'src' + token, 'dst' + token
    uri = destination(Path(store), source)
    folder = Path('drill-' + token)
    folder.mkdir(mode=0o700)
    password = 'Qa9_' + secrets.token_hex(16)
    tenant_file = folder / 'tenant.cnf'
    tenant_file.write_text('[client]\npassword="' + password + '"\n')
    print('New tenant drill', source, target, folder, flush=True)

    def sql(statement, tenant='sys', empty=False, transient=False, timeout=90):
        default = '--no-defaults' if empty else '--defaults-file=' + (
            root if tenant == 'sys' else str(tenant_file))
        cmd = ['mysql', default, '--protocol=TCP', '-h127.0.0.1', '-P', port,
               '-u', 'root@' + tenant, '--connect-timeout=10', '-BN']
        p = subprocess.run(cmd, input=(statement + ';\n').encode(),
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout)
        if p.returncode:
            if transient:
                return ''
            code = re.search(rb'ERROR [0-9]+', p.stderr)
            raise SystemExit('SQL failure ' + (code.group().decode() if code else 'unknown'))
        return p.stdout.decode().strip()

    def user(statement):
        return sql(statement, source)

    require(sql('SELECT zone FROM oceanbase.DBA_OB_ZONES') == 'zone1', 'Requires baseline zone1')
    for name in (source, target):
        sql("CREATE RESOURCE UNIT {0}_unit MAX_CPU 1, MIN_CPU 1, MEMORY_SIZE '2G', "
            "DATA_DISK_SIZE '2G', LOG_DISK_SIZE '3G'".format(name))
        sql("CREATE RESOURCE POOL {0}_pool UNIT='{0}_unit', UNIT_NUM=1, ZONE_LIST=('zone1')".format(name))
    sql("CREATE TENANT {0} PRIMARY_ZONE='zone1', LOCALITY='F@zone1', "
        "RESOURCE_POOL_LIST=('{0}_pool') SET ob_tcp_invited_nodes TO '%'".format(source))
    wait(lambda: sql('SELECT 1', source, True, True) == '1', 150)
    sql("ALTER USER root IDENTIFIED BY '{}'".format(password), source, True)
    user("CREATE DATABASE continuity; CREATE TABLE continuity.probe(id INT PRIMARY KEY, note VARCHAR(32)); "
         "INSERT INTO continuity.probe VALUES (1201, 'physical-recovery')")
    print('Probe committed. Enabling archive', flush=True)
    user("ALTER SYSTEM SET LOG_ARCHIVE_DEST='LOCATION={}'".format(uri % 'archive'))
    user('ALTER SYSTEM ARCHIVELOG')
    wait(lambda: 'DOING' in user('SELECT status FROM oceanbase.DBA_OB_ARCHIVELOG').splitlines())
    user("ALTER SYSTEM SET DATA_BACKUP_DEST='{}'".format(uri % 'data'))
    user('ALTER SYSTEM BACKUP DATABASE')

    def backed_up():
        result = user('SELECT status,result FROM oceanbase.DBA_OB_BACKUP_JOB_HISTORY '
                      'ORDER BY job_id DESC LIMIT 1')
        require(not result.startswith(('FAILED', 'CANCELED')), 'Backup failed')
        return result == 'COMPLETED\t0'

    wait(backed_up)
    tid = int(sql("SELECT tenant_id FROM oceanbase.DBA_OB_TENANTS WHERE tenant_name='%s'" % source))
    minimum = int(sql("SELECT min_restore_scn FROM oceanbase.CDB_OB_BACKUP_SET_FILES WHERE tenant_id=%d "
                      "AND file_status='AVAILABLE' ORDER BY backup_set_id DESC LIMIT 1" % tid))
    print('Backup COMPLETED, minimum SCN', minimum, flush=True)

    def covered():
        user("INSERT INTO continuity.probe VALUES (2001,'tick') ON DUPLICATE KEY UPDATE note=RIGHT(UUID(),12)")
        row = sql("SELECT checkpoint_scn FROM oceanbase.CDB_OB_ARCHIVELOG WHERE tenant_id=%d "
                  "AND status='DOING' ORDER BY round_id DESC LIMIT 1" % tid)
        return row and int(row) >= minimum

    wait(covered)
    where = "tenant_id=1 AND restore_tenant_name='%s'" % target

    def job():
        result = sql('SELECT job_id FROM oceanbase.CDB_OB_RESTORE_PROGRESS WHERE ' + where +
                     ' UNION SELECT job_id FROM oceanbase.CDB_OB_RESTORE_HISTORY WHERE ' + where)
        return int(result) if result else None

    require(job() is None, 'Unexpected existing restore')
    try:
        sql("ALTER SYSTEM RESTORE {} FROM '{},{}' WITH 'pool_list={}_pool&locality=F@zone1'".format(
            target, uri % 'data', uri % 'archive', target), timeout=90)
    except subprocess.TimeoutExpired:
        print('Restore client timeout. Checking server job without resubmitting', flush=True)
    number = wait(job, 120)
    print('Restore job', number, flush=True)

    def restored():
        line = sql('SELECT status,restore_scn,restore_tenant_id FROM oceanbase.CDB_OB_RESTORE_HISTORY '
                   'WHERE ' + where + ' AND job_id=%d' % number)
        if not line:
            return None
        status, scn, dest = line.split('\t')
        require(status == 'SUCCESS' and int(scn) >= minimum, 'Restore history check failed')
        return int(dest)

    dest = wait(restored)
    wait(lambda: sql("SELECT status FROM oceanbase.DBA_OB_TENANTS WHERE tenant_id=%d AND tenant_name='%s'"
                     % (dest, target)) == 'NORMAL', 180)
    wait(lambda: sql("SET SESSION ob_read_consistency='WEAK'; SELECT id,note FROM continuity.probe "
                     "WHERE id=1201", target, transient=True) == '1201\tphysical-recovery', 150)
    print('PASS restore', number, dest, 'NORMAL, original row verified')


if __name__ == '__main__':
    drill(*sys.argv[1:])
