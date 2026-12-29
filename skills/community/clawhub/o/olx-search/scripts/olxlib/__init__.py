"""
OLX.ua пошук + деталі через curl_cffi (без браузера).

Використання:
  python olx_search.py --query ipad-lte --price-from 7000 --price-to 10000
  python olx_search.py --query macbook --workers 16 --max-pages 5 --out /tmp/olx
  python olx_search.py --queries "решітка мазда 3,решетка радиатора mazda 3" \
      --price-from 300 --price-to 8000 --title-include "мазд[ау]? *3|mazda *3" \
      --title-exclude "мазда 6|cx" --no-flags --out /tmp/olx

Обмеження OLX: видача ріжеться (~1000 оголошень / 25 сторінок). Якщо діапазон
впирається в cap — скрипт САМ ділить ціновий діапазон навпіл рекурсивно, поки
кожен піддіапазон не влазить. Без цінового фільтра ділити нічим — виводить
попередження (додай --price-from/--price-to). Сигнали cap: «Ми знайшли N» >=1000,
«Ми знайшли понад 1000» або page=25 у hrefs (рахуються ДО обрізки --max-pages);
якщо --max-pages обрізав пагінатор — окреме попередження про частковий результат.
Банер OLX «Ми не знайшли оголошень» / «Ми нічого не знайшли» = 0 результатів
(фолбек-картки відкидаються). JSON-оголошення: images (JSON-LD image, до 10 URL),
seller.name (user-profile-link), seller.member_since/last_seen/uuid/rating.

Куки: --cookies <path> (Netscape jar; з 2026-08 достатньо порожнього файлу —
CloudFront блокує не-браузерний TLS-відбиток, curl_cffi емулює TLS Chrome і працює без куків). Дефолт — olx_cookies.txt поруч зі скриптом;
відсутній файл — лише попередження, робота продовжується без кук.
Стан: --state за замовчуванням any (фільтр стану ламає нішові категорії).
Вивід: {out}_report.md (таблиця + описи) та {out}_data.json (повні дані);
--summary/--top N обмежують stdout. 0 результатів → exit 2 + підказка.
--no-details: ціна з картки (data-testid="ad-price"); деталі перекривають її лише
ненульовою ціною. --city REGEX — фільтр міста картки (re.I, матч будь-де) до деталей.
"""
