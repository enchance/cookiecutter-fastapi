import os, asyncio, pytz, arrow, time
from datetime import datetime as dt
from typing import Annotated

# import pandas as pd
from fastapi import APIRouter, Response
from fastapi.params import Depends
# from gotrue import AuthResponse
from sqlmodel import select, update
from sqlmodel.ext.asyncio.session import AsyncSession
from dotenv import load_dotenv
from supabase_auth import AuthResponse

from core.config import supabase_client, get_session_context
from core import ic, SessionDep, Envs
from core.models import Option
from core.config import settings as s
from authentication import RoleCache, SystemOptionsCache, AccountSvc, Can, Role, Account, Ban
from .data import SEED_ACCOUNTS, SEED_SYSTEM_OPTIONS, SEED_ROLES  # noqa
from .devroutes import devrouter  # noqa


load_dotenv()


# BINANCE_KEY = os.getenv('BINANCE_KEY')
# BINANCE_SECRET = os.getenv('BINANCE_SECRET')


@devrouter.get('/seed')
async def seed(session: SessionDep) -> dict[str, int]:
    """Seed initial data to the db"""


    # def _cache_system_options():
    #     cache = SystemOptionsCache(**{i['name']: i['value'] for i in SEED_SYSTEM_OPTIONS})
    #     cache.pk = 'system-options'
    #     cache.save()

    async def _custom_user_permissions():
        account = await AccountSvc.get_by_email('user1@gmail.com', session=session)
        account.custom_permissions = [Can.ban_user]
        session.add(account)
        await session.commit()


    if os.getenv('ENV') == Envs.development:
        dict_ = {
            'roles': await AppSeeder.generate_roles(session),
            'system_options': await AppSeeder.generate_system_options(session),
            'account': await AppSeeder.generate_accounts(session),

            # 'exchanges_count': await AppSeeder.seed_exchanges(session=session),
        }

        # if s.USE_CACHE:
        #     _cache_system_options()
        # await _custom_user_permissions()

        return dict_


class AppSeeder:

    @classmethod
    async def generate_accounts(cls, session: AsyncSession) -> int:
        total = 0
        total += await cls._account_creator(SEED_ACCOUNTS['superadmin'], is_superadmin=True, session=session)
        total += await cls._account_creator(SEED_ACCOUNTS['admin'], is_admin=True, session=session)
        total += await cls._account_creator(SEED_ACCOUNTS['moderator'], is_moderator=True, session=session)
        total += await cls._account_creator(SEED_ACCOUNTS['user'], session=session)
        return total


    @staticmethod
    async def _account_creator(account_data: list[tuple], *, is_moderator: bool = False, is_admin: bool = False,
                               is_superadmin: bool = False, session: AsyncSession) -> int:
        count = 0

        # stmt = select(Account.email)  # noqa
        # exec_ = await session.exec(stmt)
        # currentlist = exec_.all()

        for fields in account_data:
            d = dict(zip(['email', 'firstname', 'lastname', 'roles'], fields))
            d['is_banned'] = False
            new_dict = {key: d.pop(key) for key in ['firstname', 'lastname']}

            # if d['email'] in currentlist:
            #     continue

            # ic(d)
            resp: AuthResponse = supabase_client.auth.sign_up({
                'email': d.pop('email'),
                'password': os.getenv('DEV_EMAIL_PASSWORD'),
            })
            stmt = update(Account).where(Account.id == resp.user.id).values(**d)  # noqa
            await session.exec(stmt)
            await session.commit()

            # account = await Account.create(**d, is_moderator=is_moderator, is_admin=is_admin,
            #                                is_superadmin=is_superadmin, session=session)

            count += 1

        # Ban user: Cannot implement this here since the db trigger may not have finished yet
        # account = await Account.get('user-banned@gmail.com', session=session)
        # authorizer = await Account.get(os.getenv('DEV_EMAIL_ADMIN'), session=session)
        # await Account.ban(authorizer=authorizer, to_ban=account, notes='Meh', session=session)

        return count


    @staticmethod
    async def generate_roles(session: AsyncSession) -> int:
        count = 0

        stmt = select(Role.name)  # noqa
        exec_ = await session.exec(stmt)
        currentlist = exec_.all()

        for name, perms in SEED_ROLES.items():
            if name in currentlist:
                continue

            role = Role(name=name, permissions=perms)  # noqa
            session.add(role)
            count += 1

            # # Caching
            # if s.USE_CACHE:
            #     cache = RoleCache(name=name, permissions=list(perms))
            #     cache.pk = name
            #     cache.save()

        if session.new:
            await session.commit()
        return count


    @staticmethod
    async def generate_system_options(session: AsyncSession):
        count = 0

        stmt = select(Option.id).where(Option.is_user == False)  # noqa
        exec_ = await session.exec(stmt)  # noqa
        if _ := exec_.one_or_none():
            return 0

        option = Option(options=SEED_SYSTEM_OPTIONS.model_dump(), is_user=False)
        session.add(option)
        count += 1

        # # Caching
        # if s.USE_CACHE:
        #     cache = SystemOptionsCache(**{i['name']: i['value'] for i in SEED_SYSTEM_OPTIONS})
        #     cache.pk = 'system-options'
        #     cache.save()

        if session.new:
            await session.commit()
        return count
