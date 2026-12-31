# Пример: deliverability

## Вход

```bash
python3 scripts/deliverability.py --demo
```

## Выход

```
Оценка доставляемости: 35/100 (плохо)

SPF:
  запись: v=spf1 include:_spf.provider.example a:mx.example.net ip4:203.0.113.10 ~all
  all: ~all  include: 1  ip4: 1  ip6: 0  lookup: 2  +all: нет
DKIM:
  селектор: default  ключ: rsa
  длина ключа: 1024 бит  align: не указан (relaxed по умолчанию)
DMARC:
  запись: v=dmarc1; p=none; sp=none; adkim=r; aspf=r; pct=100
  p=none  sp=none  adkim=r  aspf=r  pct=100
Риск баунса:
  общий риск: высокий  (100/100)
  почтовых ящиков: 12000  hard-bounce: 4.2%  soft: 12.0%
  list-unsubscribe: нет  PTR: нет  подтверждающий отклик: нет

Что чинить (по приоритету):
  [medium] DKIM_SHORT_KEY: DKIM-ключ короче 2048 бит (1024)
      фикс: Перевыпустите RSA-ключ на 2048 бит
  [medium] DMARC_NONE: DMARC p=none: политика только наблюдает, но не защищает
      фикс: После прогрева переключите на p=quarantine, затем p=reject
  [high] BOUNCE_HARD: Жёсткий баунс 4.2% — выше порога 3%
      фикс: Чистите базу: удаляйте несуществующие адреса, отключайте неактивных получателей
  [medium] BOUNCE_VOLUME: 12000 почтовых ящиков: нужна прогревающая отправка
      фикс: Начните с 50–200 писем в день и наращивайте объём
  [high] NO_LIST_UNSUBSCRIBE: Нет list-unsubscribe: р
```

## Что этот навык НЕ делает

- не выходит в сеть и не вызывает внешние API;
- не придумывает факты, которых нет во входных данных;
- не меняет файлы на диске (режим read-only).
