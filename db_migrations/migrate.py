"""
Sistema de Database Migrations
Stack: stdlib (sqlite3, hashlib, pathlib)
"""
import sqlite3, hashlib, json
from pathlib import Path
from datetime import datetime

MIGRATIONS_DIR = Path("./migrations")

class MigrationRunner:
    def __init__(self, db="app.db"):
        self.conn = sqlite3.connect(db)
        self.conn.execute("""CREATE TABLE IF NOT EXISTS schema_migrations (
            version TEXT PRIMARY KEY, name TEXT NOT NULL,
            checksum TEXT NOT NULL, applied_at TEXT NOT NULL)""")
        self.conn.commit()

    def _applied(self) -> set:
        return {r[0] for r in self.conn.execute("SELECT version FROM schema_migrations").fetchall()}

    def migrate(self):
        MIGRATIONS_DIR.mkdir(exist_ok=True)
        pending = sorted([f for f in MIGRATIONS_DIR.glob("*.sql")
                          if f.stem.split("_")[0] not in self._applied()])
        if not pending: print("✓ Banco atualizado."); return
        for f in pending:
            ver = f.stem.split("_")[0]
            name = "_".join(f.stem.split("_")[1:])
            sql = f.read_text()
            try:
                print(f"  Aplicando {f.name}...")
                self.conn.executescript(sql)
                self.conn.execute("INSERT INTO schema_migrations VALUES (?,?,?,?)",
                    (ver, name, hashlib.md5(sql.encode()).hexdigest(), datetime.now().isoformat()))
                self.conn.commit()
                print(f"  ✓ {f.name} OK")
            except Exception as e:
                self.conn.rollback(); print(f"  ✗ Erro: {e}"); raise

    def status(self):
        rows = self.conn.execute("SELECT version, name, applied_at FROM schema_migrations ORDER BY version").fetchall()
        print("\n=== MIGRATIONS ===")
        if not rows: print("Nenhuma aplicada."); return
        for v, n, at in rows: print(f"  ✓ [{v}] {n} — {at[:10]}")

def create_sample_migrations():
    MIGRATIONS_DIR.mkdir(exist_ok=True)
    (MIGRATIONS_DIR/"001_create_users.sql").write_text(
        "CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY AUTOINCREMENT, email TEXT UNIQUE NOT NULL, name TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP);")
    (MIGRATIONS_DIR/"002_create_products.sql").write_text(
        "CREATE TABLE IF NOT EXISTS products (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, price REAL NOT NULL, stock INTEGER DEFAULT 0);")
    (MIGRATIONS_DIR/"003_add_user_role.sql").write_text(
        "ALTER TABLE users ADD COLUMN role TEXT DEFAULT 'user';")
    print("✓ Migrations criadas em ./migrations/")

if __name__ == "__main__":
    create_sample_migrations()
    runner = MigrationRunner()
    runner.migrate()
    runner.status()
