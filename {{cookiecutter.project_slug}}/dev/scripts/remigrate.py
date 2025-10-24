#!/usr/bin/env python3

import subprocess, os
from dotenv import load_dotenv
from supabase import create_client
from icecream import ic


load_dotenv()
SUPABASE_URL = os.getenv('SUPABASE_URL')
SUPABASE_SERVICE_KEY = os.getenv('SUPABASE_SERVICE_KEY')
SUPABASE_SECRET = os.getenv('SUPABASE_SECRET')
supabase_client = create_client(SUPABASE_URL, SUPABASE_SERVICE_KEY)

PG_CONTAINER = 'supabase_db_eveman'


# PG_VOLUME = 'supabase_db_eveman'

def migrate():
    script = """
    echo "[Generating migrations...]" \
        && alembic downgrade base \
        && rm -rf migrations/versions/* \
        && alembic revision --autogenerate \
        && alembic upgrade head \
        && echo '[Migrations complete]'
    """
    subprocess.run(script, shell=True)


def clear_buckets():
    buckets = ['uploads']

    try:
        print('[Clearing buckets...]')
        for i in buckets:
            supabase_client.storage.empty_bucket(i)
        print('[Buckets cleared]')
    except Exception as e:
        ic(e)
        raise


def sql_func():
    script = f"""
    echo "[SQL Functions...]" \
        && docker cp dev/sql/ {PG_CONTAINER}:/tmp \
        && docker exec -t {PG_CONTAINER} psql -U postgres -d postgres -f /tmp/sql/functions.sql \
        && docker exec -t {PG_CONTAINER} psql -U postgres -d postgres -f /tmp/sql/policies.sql \
        && echo "[SQL Functions + Policies complete]"
    """
    subprocess.run(script, shell=True)


def seed():
    try:
        # Delete all users
        if response := supabase_client.auth.admin.list_users():
            for user in response:
                supabase_client.auth.admin.delete_user(user.id)
    except Exception as e:
        ic(e)
        raise

    script = """
    echo "[Seeding...]"
    curl localhost:8000/dev/seed
    """
    subprocess.run(script, shell=True)
    print('[Seeding complete]')


def main():
    migrate()
    clear_buckets()
    sql_func()
    seed()


if __name__ == '__main__':
    main()
