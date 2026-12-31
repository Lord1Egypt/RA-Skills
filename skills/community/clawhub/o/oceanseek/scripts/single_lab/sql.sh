(
  set -euo pipefail
  set +x
  umask 077
  client=$(command -v mysql || command -v mariadb)
  cnf=$(mktemp)
  trap 'rm -- "$cnf"' EXIT
  db_password | python3 -c '
import json, sys
password = sys.stdin.read().rstrip("\r\n")
if not password or "\n" in password or "\r" in password:
    sys.exit("Invalid credential")
print("[client]")
print("password=" + json.dumps(password, ensure_ascii=False))
' > "$cnf"
  SQL=("$client" --defaults-file="$cnf" --protocol=TCP -h127.0.0.1
       -P "$SQL_PORT" -u root@sys --connect-timeout=15 --batch -N)
  db="qa_$(date +%Y%m%d%H%M%S)_$RANDOM"
  echo "Test database: $db"
  "${SQL[@]}" -e "SELECT VERSION(); CREATE DATABASE $db;"
  "${SQL[@]}" "$db" <<'SQL'
CREATE TABLE txn_probe (id INT PRIMARY KEY, note VARCHAR(32));
START TRANSACTION;
INSERT INTO txn_probe VALUES (1,'committed');
COMMIT;
START TRANSACTION;
INSERT INTO txn_probe VALUES (2,'rolled-back');
ROLLBACK;
SQL
  result=$("${SQL[@]}" "$db" -e 'SELECT id,note FROM txn_probe ORDER BY id;')
  printf '%s\n' "$result"
  test "$result" = $'1\tcommitted'
  echo 'SQL PASS'
)
