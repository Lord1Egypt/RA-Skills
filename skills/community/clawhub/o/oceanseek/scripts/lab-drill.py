"""Readback drills for a dedicated single-lab instance. Called by lab-ops.sh."""
from pathlib import Path
import re
import secrets
import subprocess
import sys
import time


def require(ok, what):
    if not ok:
        raise SystemExit(what)


def drill(port, cnf, db):
    require(re.fullmatch(r'qa_[0-9]+_[0-9]+', db), 'Missing installation probe')
    user = 'read' + secrets.token_hex(5)
    table = 'flash' + secrets.token_hex(5)

    def query(stmt, cred=None, expect_error=None):
        name = 'root@sys'
        file = Path(cnf)
        if cred:
            name = user + '@sys'
            file = file.parent / 'reader.cnf'
            file.write_text('[client]\npassword="' + cred + '"\n')
        cmd = ['mysql', '--defaults-file=' + str(file), '--protocol=TCP', '-h127.0.0.1',
               '-P', port, '-u', name, '-BN', '--connect-timeout=10', db]
        result = subprocess.run(cmd, input=(stmt + ';\n').encode(), stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, timeout=45)
        if expect_error:
            require(result.returncode and ('ERROR ' + expect_error).encode() in result.stderr,
                    'Expected SQL rejection ' + expect_error)
        elif result.returncode:
            code = re.search(rb'ERROR [0-9]+', result.stderr)
            raise SystemExit(code.group().decode() if code else 'SQL error')
        return result.stdout.decode().strip()

    def level():
        fields = query("SHOW PARAMETERS LIKE 'syslog_level'").split('\t')
        require('DYNAMIC_EFFECTIVE' in fields, 'Not a dynamic parameter')
        value = fields[fields.index('syslog_level') + 2]
        require(re.fullmatch('[A-Z]+', value), 'Unexpected level')
        return value

    def change(value):
        query("ALTER SYSTEM SET syslog_level='%s'" % value)
        for _ in range(15):
            if level() == value:
                return
            time.sleep(2)
        raise SystemExit('Parameter not effective')

    old = level()
    try:
        change('WARN' if old != 'WARN' else 'ERROR')
    finally:
        change(old)
    print('PASS dynamic parameter and original value')
    first, second = ['Qa9_' + secrets.token_hex(16) for _ in range(2)]
    reader = "'%s'@'%%'" % user
    query("CREATE USER {} IDENTIFIED BY '{}'".format(reader, first))
    try:
        query('GRANT SELECT ON {}.txn_probe TO {}'.format(db, reader))
        probe = 'SELECT note FROM txn_probe WHERE id=1'
        require(query(probe, first) == 'committed', 'Initial login')
        query('DELETE FROM txn_probe WHERE 1=0', first, '1142')
        query("ALTER USER {} IDENTIFIED BY '{}'".format(reader, second))
        query(probe, first, '1045')
        require(query(probe, second) == 'committed', 'Rotated login')
    finally:
        query('DROP USER ' + reader)
    print('PASS SELECT-only account, password rotation and old credential rejection')
    query('CREATE TABLE {0}(id INT PRIMARY KEY); INSERT INTO {0} VALUES(77)'.format(table))
    query('SET SESSION recyclebin=ON; DROP TABLE ' + table)
    query('SELECT id FROM ' + table, expect_error='1146')
    entry, = [r.split('\t')[0] for r in query('SHOW RECYCLEBIN').splitlines()
              if '\t' + table + '\t' in r]
    require(re.fullmatch(r'[\w$]+', entry), 'Unexpected recycle bin entry')
    query('FLASHBACK TABLE `%s` TO BEFORE DROP' % entry)
    require(query('SELECT id FROM ' + table) == '77', 'Flashback mismatch')
    print('PASS flashback and fresh SQL login')


if __name__ == '__main__':
    drill(*sys.argv[1:])
