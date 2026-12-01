# API

`POST /api/upload` accepts multipart `file` and returns a random `dataset_id` plus profile. `POST /api/query` takes `dataset_id`, `question`, and optional `debug`; it returns `scalar`, `table`, `chart`, `eda`, or safe `error` JSON.

`POST /api/eda` takes a dataset id. `POST /api/dataset/{dataset_id}/sheet` takes a sheet name and resets query context. Debug details are returned only when server `DEBUG=true` and requested.

