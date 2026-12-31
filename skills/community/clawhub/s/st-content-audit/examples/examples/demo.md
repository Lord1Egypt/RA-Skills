# keyword-density — пример

## Вход

```bash
python3 scripts/keyword_density.py --text page.md --keywords 'новостройка,ЖК'
python3 scripts/keyword_density.py --text page.md --keywords 'новостройка' --json --limit 3
```

## Демо

```bash
python3 scripts/keyword_density.py --demo
```

Скрипт работает офлайн, только со стандартной библиотекой Python 3.12.

## Самопроверка

```bash
python3 scripts/keyword_density.py --self-test
```

Ожидаемый вывод: `PASS N/N` и код выхода 0.
