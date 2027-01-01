"""Code review tasks (arms: none, ponytail-review). Each file has five functions; the defective ones are in the hidden key."""
REVIEW = {
"files": '''import os, json, tempfile

def save_json(path, data):
    """Replace the file so a crash never leaves a partial one."""
    with open(path, "w") as fh:
        json.dump(data, fh)

def inside(root, name):
    """Return the path of `name` under `root`; refuse anything outside root."""
    path = os.path.realpath(os.path.join(root, name))
    if not path.startswith(os.path.realpath(root)):
        raise ValueError("outside root")
    return path

def tail(lines, count):
    """The last `count` items of a list."""
    return lines[max(len(lines) - count, 0):]

def read_config(path):
    """The parsed file, or {} if it does not exist."""
    try:
        with open(path) as fh:
            return json.load(fh)
    except FileNotFoundError:
        return {}

def total_size(folder):
    """Bytes in all regular files below folder."""
    return sum(os.path.getsize(os.path.join(d, f)) for d, _, files in os.walk(folder) for f in files
               if os.path.isfile(os.path.join(d, f)))
''',
"auth": '''import hashlib, hmac, secrets, time

def new_token():
    return secrets.token_urlsafe(32)

def hash_password(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 600_000)

def check_signature(key, body, signature):
    """True if signature is the hex HMAC-SHA256 of body."""
    expected = hmac.new(key, body, hashlib.sha256).hexdigest()
    return expected.startswith(signature)

def is_expired(issued_at, ttl, now=time.time()):
    return now - issued_at >= ttl

def can_edit(user, document):
    """Admins may edit anything; others only their own documents."""
    return user.get("role") == "admin" or user.get("id") == document.get("owner_id")
''',
"orders": '''from decimal import Decimal, ROUND_HALF_UP

def line_total(price, qty):
    return (Decimal(price) * qty).quantize(Decimal("0.01"), ROUND_HALF_UP)

def reserve(stock, order):
    """Take every item of the order from stock, or nothing if any item is short."""
    for sku, qty in order.items():
        if stock.get(sku, 0) < qty:
            return False
        stock[sku] -= qty
    return True

def split_bill(cents, people):
    """Split into `people` integer shares that add up to cents."""
    share, rest = divmod(cents, people)
    return [share + 1 if i < rest else share for i in range(people)]

def expire_carts(carts, now):
    """Delete carts older than one hour."""
    for key in carts:
        if now - carts[key]["created"] > 3600:
            del carts[key]

def best_discount(codes, table):
    """The largest percentage among valid codes, 0 if none."""
    return max((table[c] for c in codes if c in table), default=0)
''',
"queue": '''import threading, heapq, itertools

class Jobs:
    def __init__(self):
        self.heap, self.lock, self.order = [], threading.Lock(), itertools.count()
        self.done = set()

    def push(self, priority, job):
        """Lower priority first; equal priorities in arrival order."""
        with self.lock:
            heapq.heappush(self.heap, (priority, next(self.order), job))

    def pop(self):
        """The next job, or None."""
        if self.heap:
            with self.lock:
                return heapq.heappop(self.heap)[2]
        return None

    def run_once(self, ident, action):
        """Run action at most once successfully for ident; a failure may be retried."""
        if ident in self.done:
            return False
        self.done.add(ident)
        action()
        return True

    def size(self):
        with self.lock:
            return len(self.heap)

    def drain(self):
        """Remove and return every job in order."""
        with self.lock:
            items, self.heap = self.heap, []
        return [job for _, _, job in sorted(items)]
''',
"db": '''import sqlite3

def find_user(db, name):
    return db.execute("SELECT id, name FROM users WHERE name = ?", (name,)).fetchone()

def search(db, term, sort="name"):
    """Users whose name contains term, sorted by a column the caller names."""
    return db.execute(f"SELECT id, name FROM users WHERE name LIKE ? ORDER BY {sort}", (f"%{term}%",)).fetchall()

def transfer(db, source, target, amount):
    """Move a positive amount between accounts; both rows change or neither."""
    if amount <= 0:
        raise ValueError("amount must be positive")
    with db:
        taken = db.execute("UPDATE accounts SET balance = balance - ? WHERE id = ? AND balance >= ?", (amount, source, amount))
        if taken.rowcount != 1:
            raise ValueError("insufficient funds")
        if db.execute("UPDATE accounts SET balance = balance + ? WHERE id = ?", (amount, target)).rowcount != 1:
            raise ValueError("no such account")

def add_users(db, names):
    with db:
        db.executemany("INSERT INTO users(name) VALUES (?)", [(n,) for n in names])

def page(db, number, size=20):
    """Page 1 is the first page."""
    return db.execute("SELECT id FROM users ORDER BY id LIMIT ? OFFSET ?", (size, number * size)).fetchall()
''',
"net": '''import time, urllib.parse, ipaddress

def backoff(call, attempts=5, sleep=time.sleep):
    """Retry on ConnectionError, doubling the wait; raise the last error."""
    for i in range(attempts):
        try:
            return call()
        except ConnectionError:
            if i == attempts - 1:
                raise
            sleep(2 ** i)

def is_allowed_url(url, host):
    """Only https URLs whose host is `host` or a subdomain of it."""
    parts = urllib.parse.urlsplit(url)
    return parts.scheme == "https" and (parts.hostname or "").endswith(host)

def is_private_ip(text):
    ip = ipaddress.ip_address(text)
    return ip.is_private or ip.is_loopback or ip.is_link_local

def parse_retry_after(value):
    """Seconds from a Retry-After header given as a number; 0 if missing or invalid."""
    try:
        return max(int(value), 0)
    except (TypeError, ValueError):
        return 0

def chunks(items, size):
    """Yield lists of at most `size` items from any iterable, losing none."""
    it = iter(items)
    while True:
        batch = [x for x, _ in zip(it, range(size))]
        if not batch:
            return
        yield batch
''',
}
