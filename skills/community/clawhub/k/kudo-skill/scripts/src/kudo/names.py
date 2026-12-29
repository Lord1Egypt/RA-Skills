"""What the names of services mean. They are the names of Nmap 7.993, and of the restricted build of Nerva.

names.txt holds every name that this version of Nmap can report. The image makes it from Nmap. It is not built if the
list has changed, so that a new name gets its place here. A name in no list is an open question, never a clean result.
"""

from __future__ import annotations

import re
from functools import cache
from importlib import resources

# Services that send a login or the whole session as clear text, and that cannot switch to TLS
CLEAR = {
    "telnet": "Telnet", "telnet-proxy": "Telnet", "tn3270": "Telnet for mainframes", "login": "rlogin", "shell": "rsh",
    "exec": "rexec", "rexec": "rexec", "vnc": "VNC", "nuuo-vnc": "VNC", "pop2": "POP2", "pop3pw": "poppassd",
    "cvspserver": "The CVS server", "asterisk": "The Asterisk manager", "james-admin": "The administration of James",
    "irc": "IRC", "irc-proxy": "IRC", "uucp": "UUCP", "zftp-admin": "The administration of an FTP server",
}  # fmt: skip
# Services that can switch to TLS after the start. Whether this one does is a result of testssl.sh
UPGRADE = {
    "ftp": "FTP", "ftp-proxy": "FTP", "pop3": "POP3", "pop3-proxy": "POP3", "imap": "IMAP", "imap-proxy": "IMAP",
    "smtp": "SMTP", "smtp-proxy": "SMTP", "submission": "SMTP", "ldap": "LDAP", "nntp": "NNTP", "nntp-proxy": "NNTP",
    "sieve": "ManageSieve", "xmpp": "XMPP", "xmpp-client": "XMPP", "xmpp-server": "XMPP", "jabber": "XMPP",
}  # fmt: skip
# How testssl.sh calls the start of TLS for them
STARTTLS = {
    "smtp": "smtp", "smtp-proxy": "smtp", "submission": "smtp", "imap": "imap", "imap-proxy": "imap", "pop3": "pop3",
    "pop3-proxy": "pop3", "ftp": "ftp", "ftp-proxy": "ftp", "ldap": "ldap", "postgresql": "postgres",
    "greenplum": "postgres", "pgbouncer": "postgres", "mysql": "mysql", "nntp": "nntp", "nntp-proxy": "nntp",
    "sieve": "sieve", "xmpp": "xmpp", "xmpp-client": "xmpp", "jabber": "xmpp", "xmpp-server": "xmpp-server",
}  # fmt: skip
# Databases, caches and message queues
DATABASES = set(
    "4d-server activemq adabas adabas-d amqp apachemq ca-mq cassandra cassandra-native clickhouse couchbase-tap "
    "couchdb datamaxdb db2 drda elasticsearch fastobjects-db filemaker-xdbc firebird greenplum h2 hadoop-ipc "
    "hazelcast hbase ibm-db2 ibm-mqseries influxdb informix intersys-cache java-message-service jdbc kafka kdb "
    "kumo-server mapreduce maxdb memcache memcached minisql monetdb mongod mongodb mqtt ms-sql-m ms-sql-s mssql mysql "
    "mysqlx nats ndb_mgmd nutcracker oracle oracle-db-rmi oracle-tns oracledb pgbouncer pgpool postgresql progress "
    "psql psql-btrieve redis redissentinel rethinkdb-client rethinkdb-intracluster riak-pbc rtrdb sand-db saphdb "
    "sonicmq sphinx-search stomp sybase sybase-adaptive sybase-backup sybase-monitor sybaseanywhere tarantool "
    "teradata transbase valentinadb vertica zookeeper".split()
)
DATABASE_PRODUCTS = re.compile(
    r"CouchDB|Elasticsearch|OpenSearch|InfluxDB|ClickHouse|Neo4j|RethinkDB|ArangoDB|MarkLogic|Solr|Cassandra|RabbitMQ"
    r"|ActiveMQ|Hadoop|etcd|Consul|Kibana|phpMyAdmin|Prometheus",
    re.I,
)
# Somebody who connects gets a shell. Most of these are traces of an attack
SHELLS = set("BackOrifice arucer backdoor bind-shell bindshell darkcomet meterpreter mydoom netbus winshell".split())
# Remote control of a system or of its programs
MANAGEMENT = {
    "vnc": "VNC", "nuuo-vnc": "VNC", "docker": "The Docker control port", "docker-swarm": "The Docker control port",
    "snmp": "SNMP", "asf-rmcp": "IPMI", "adb": "The Android debug port", "jdwp": "The Java debug port",
    "radmin": "Radmin", "X11": "X11", "cisco-smartinstall": "Cisco Smart Install", "winbox": "WinBox",
    "consul": "Consul", "consul-rpc": "Consul", "rpcapd": "The remote packet capture",
}  # fmt: skip
# Nmap's table of port numbers has these names too. They are the services above inside of TLS
WITH_TLS = set("https https-alt imaps pop3s smtps submissions ldaps ftps ftps-data ircs telnets nntps sips".split())
SHARE_SERVICES = set("rsync nfs mountd iscsi nbd".split())
# Programs that answer like a website. Nmap uses such a list for its own scripts
WEBSITES = re.compile(
    r"http|(?:ipp|vnc-http|oem-agent|soap|caldav|carddav|webdav|hnap|wbem|wsman|xml-rpc|ntop-http|webcache"
    r"|websocket)$"
)


@cache
def known() -> frozenset[str]:
    """Read only when a scan is judged, because the list exists only in the image."""
    names = resources.files("kudo").joinpath("names.txt").read_text(encoding="utf-8").split()
    lists = (CLEAR, UPGRADE, STARTTLS, WITH_TLS, DATABASES, SHELLS, MANAGEMENT, SHARE_SERVICES)
    return frozenset(names).union(*lists)


def is_website(name: str) -> bool:
    return bool(WEBSITES.match(name))
