"""Authentication boundary for the hosted workspace only."""

import hmac
import os
import re
import secrets
from pathlib import Path
from threading import Lock
from time import monotonic
from uuid import UUID

import httpx
from fastapi import HTTPException
from sqlalchemy import event, text


class Accounts:
    def __init__(self, project, key, password):
        if not re.fullmatch("[a-z0-9]{20}", project) or not key.startswith(
            "sb_publishable_"
        ):
            raise RuntimeError("Configure a Supabase project and publishable key")
        if len(password) < 16:
            raise RuntimeError("Set a private demo password of at least 16 characters")
        self.url = f"https://{project}.supabase.co/auth/v1"
        self.key = key
        self.password = password.encode()
        self.client = httpx.Client(timeout=8)
        self.demo_sessions = {}
        self.lock = Lock()

    @classmethod
    def hosted(cls, engine):
        # Derive the issuer from the pooler login, never from a submitted token.
        project = engine.url.username.split(".")[-1]
        secret = Path("/etc/secrets/demo-password")
        password = (
            secret.read_text().strip()
            if secret.is_file()
            else os.getenv("DEMO_PASSWORD", "")
        )
        return cls(project, os.getenv("SUPABASE_PUBLISHABLE_KEY", ""), password)

    def demo_login(self, password):
        if not hmac.compare_digest(password.encode(), self.password):
            raise HTTPException(401, "Incorrect demo password.")
        with self.lock:
            now = monotonic()
            self.demo_sessions = {
                k: t for k, t in self.demo_sessions.items() if t > now
            }
            if len(self.demo_sessions) >= 500:
                raise HTTPException(429, "The shared demo is busy. Try again later.")
            token = secrets.token_urlsafe(32)
            self.demo_sessions[token] = now + 8 * 3600
            return {"token": token}

    def demo_logout(self, token):
        with self.lock:
            self.demo_sessions.pop(token, None)

    def actor(self, authorization):
        scheme, _, token = authorization.partition(" ")
        invalid = HTTPException(401, "Please sign in again.")
        if scheme == "Demo":
            with self.lock:
                if self.demo_sessions.get(token, 0) > monotonic():
                    return "demo"
            raise invalid
        if scheme != "Bearer" or not token or len(token) > 8192 or not token.isascii():
            raise invalid
        try:
            response = self.client.get(
                self.url + "/user",
                headers={"apikey": self.key, "Authorization": authorization},
            )
            if response.status_code in (400, 401, 403, 404, 422):
                raise invalid
            response.raise_for_status()
            user = response.json()
            if (
                user["role"] != "authenticated"
                or user.get("is_anonymous")
                or not user.get("email")
            ):
                raise invalid
            return str(UUID(user["id"]))
        except (httpx.HTTPError, KeyError, ValueError, TypeError, AttributeError):
            raise HTTPException(
                503, "Sign-in service unavailable. Please retry."
            ) from None


def bind_actor(session, actor):
    # A weather refresh releases its connection during the third-party call.
    # Reapply the identity on *every* transaction, including after rollback.
    @event.listens_for(session, "after_begin")
    def set_actor(_session, _transaction, connection):
        connection.execute(
            text("select set_config('fasal.actor', :actor, true)"), {"actor": actor}
        )


def verify_policies(engine):
    with engine.connect() as conn:
        count = conn.scalar(
            text("""
            select count(*) from pg_policies
            where schemaname = 'fasalrakshak_live' and permissive = 'RESTRICTIVE'
              and cmd = 'ALL' and 'fasal_live_workspace' = any(roles)
              and (tablename, policyname) in (
                ('farms', 'owned_farms'), ('cycles', 'owned_cycles'), ('entries', 'owned_entries')
              ) and row_security_active(('fasalrakshak_live.' || tablename)::regclass)
        """)
        )
        if count != 3:
            raise RuntimeError(
                "Install the live farm ownership policies before starting"
            )
