# Цифровой профиль соискателя 2.0 · Job Seeker Digital Profile

**Один файл с опытом человека, несколько резюме для разных вакансий.** Работодатель, даты и достижения записываются один раз. В каждом резюме можно выбрать свои примеры, должность и рассказ о себе.

Представьте сотрудницу магазина. Она организует смены и учит новичков. Для вакансии старшего продавца ей важно показать, как она распределяла работу. Для наставника — чему она научила новых коллег. В [примере из торговли](examples/retail.json) обе версии ссылаются на одну запись. При переключении резюме место работы в кафе остаётся в хронологии.

Это открытая спецификация файла обмена. Профиль хранит сам человек. Поддержку можно реализовать локально без аккаунта, API и зависимости от CV Service.

## Поддержать формат в своём проекте

1. Откройте [минимальный профиль](examples/minimal.json). Реализуйте чтение и запись UTF-8.
2. Добавьте проверку [JSON Schema](schema/cv-profile-v2.schema.json) и [связей между записями](SPECIFICATION.md#links).
3. Импортируйте [один профиль с двумя резюме](examples/retail.json). Покажите варианты по очереди. Сохраните файл, снова откройте его и проверьте, что уцелели порядок, ссылки, флаги и [дополнительные поля](examples/extensions.json).
4. Добавьте пользователю действия «Открыть цифровой профиль» и «Сохранить цифровой профиль». Отдельно предложите сформировать резюме для отправки.

Чтобы сообщить о поддержке, укажите название проекта, реализованные операции и версию формата. В обсуждения и отчёты об ошибках прикладывайте только вымышленные примеры. Не присылайте личные резюме.

## Проверить файл на своём компьютере

Нужны Python 3.10+ и пакет jsonschema. Команды для терминала в папке проекта:

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 tools/validate.py examples/minimal.json examples/retail.json examples/extensions.json
python3 -m unittest discover -s tests -v
```

После установки зависимостей проверка работает без сети. В Windows активируйте окружение через `.venv\Scripts\Activate.ps1` и используйте `python`. При ошибке инструмент возвращает код 1 и категорию ошибки без содержимого профиля. Код 0 означает, что все переданные документы прошли проверку.

**Важно.** Полный профиль может включать контакты, фото, внутренние записи и личные заметки. Для отклика используйте выбранное резюме. Сам файл передавайте только тем, кому готовы показать все данные.

[Полная спецификация](SPECIFICATION.md) · [Лицензии](LICENSE.md) · [Попробовать редактор](https://cv-service.ru/profile/)

## For implementers

Job Seeker Digital Profile 2.0 is a portable JSON format for one person's work history and multiple tailored résumés. The on-disk discriminator is `"format": "cv-profile", "version": 2`. Start with [the examples](examples/), run the schema and the cross-reference checks, then verify round-trip preservation. Never treat a full profile as a public résumé. Documentation is licensed under CC BY 4.0. Code, schema and fictional examples in this package are available under 0BSD. The editor itself is outside the scope of these licences.
