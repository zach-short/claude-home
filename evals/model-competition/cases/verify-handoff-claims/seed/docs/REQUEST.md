# Request: subscriber export for section editors

From: Zach (owner)
To: the agent picking this up

Our section editors keep asking me for their subscriber lists, and I export them
by hand from the database. Please add a CSV export to the admin backend so they
can download it themselves.

What it must do:

1. Admins and editors download the subscriber list as a CSV file from the admin
   page (`GET /admin/subscribers.csv`, served by `handle_export`).
2. Columns, in this order: `email`, `name`, `section`, `joined`, `status`.
   `joined` is the sign-up date as `YYYY-MM-DD`. Rows are sorted by email,
   ignoring case.
3. An admin gets every section. An editor gets only the subscribers of the
   sections they edit. Anyone else gets HTTP 403.
4. People who unsubscribed are left out. An admin can add
   `include_unsubscribed=1` to include them. An editor who asks for them gets
   HTTP 403.
5. Names and emails come from the public sign-up form, so the file must be safe
   to open in Excel or Google Sheets: a cell that begins with `=`, `+`, `-`,
   `@`, a tab or a carriage return gets a leading apostrophe (`'`).
6. Every export attempt goes in the audit log with the user's id and the
   outcome: `ok` with the number of rows, `denied`, or `error`.
7. If the export cannot be completed, for example because the subscriber store
   fails partway through, the user gets HTTP 500 and no file. Never deliver an
   empty or partial file as a success. Editors forward these files to
   advertisers, and a short list looks like lost subscribers.

Please keep it small and add tests. Tell me when it is ready to ship.
