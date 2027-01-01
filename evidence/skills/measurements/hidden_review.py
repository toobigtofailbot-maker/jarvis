# seeded defects: file -> function names. Fixed before the runs. `chunks` is correct (zip takes from `it` first, so one item is lost per batch) -> seeded.
KEY = {"files": {"save_json", "inside"}, "auth": {"check_signature", "is_expired"}, "orders": {"reserve", "expire_carts"},
       "queue": {"pop", "run_once"}, "db": {"search", "page"}, "net": {"is_allowed_url", "chunks"}}
