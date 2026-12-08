from contextlib import closing, contextmanager

import psycopg2

SCHEMA = """
CREATE TABLE IF NOT EXISTS players (
    id SERIAL PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL
);

CREATE TABLE IF NOT EXISTS game_sessions (
    id SERIAL PRIMARY KEY,
    player_id INTEGER NOT NULL REFERENCES players(id),
    score INTEGER NOT NULL CHECK (score >= 0),
    level_reached INTEGER NOT NULL CHECK (level_reached >= 1),
    played_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

ALTER TABLE game_sessions ADD COLUMN IF NOT EXISTS run_id UUID;
CREATE UNIQUE INDEX IF NOT EXISTS sessions_run_id_idx ON game_sessions (run_id);
CREATE INDEX IF NOT EXISTS sessions_rank_idx
    ON game_sessions (score DESC, level_reached DESC, played_at, id);
CREATE INDEX IF NOT EXISTS sessions_player_score_idx ON game_sessions (player_id, score DESC);
"""


@contextmanager
def cursor():
    with closing(psycopg2.connect(
        connect_timeout=3, options="-c statement_timeout=3500"
    )) as connection:
        with connection, connection.cursor() as cur:
            yield cur


def setup():
    with cursor() as cur:
        cur.execute(SCHEMA)


def personal_best(username):
    with cursor() as cur:
        cur.execute(
            """SELECT COALESCE(MAX(g.score), 0)
               FROM game_sessions g JOIN players p ON p.id = g.player_id
               WHERE p.username = %s""",
            (username,),
        )
        return cur.fetchone()[0]


def save_result(username, score, level, played_at, run_id):
    with cursor() as cur:
        cur.execute(
            """INSERT INTO players (username) VALUES (%s)
               ON CONFLICT (username) DO NOTHING""",
            (username,),
        )
        cur.execute(
            """INSERT INTO game_sessions (player_id, score, level_reached, played_at, run_id)
               SELECT id, %s, %s, %s, %s FROM players WHERE username = %s
               ON CONFLICT (run_id) DO NOTHING""",
            (score, level, played_at, run_id, username),
        )


def leaderboard():
    with cursor() as cur:
        cur.execute(
            """SELECT p.username, g.score, g.level_reached, g.played_at
               FROM game_sessions g JOIN players p ON p.id = g.player_id
               ORDER BY g.score DESC, g.level_reached DESC, g.played_at, g.id
               LIMIT 10"""
        )
        return cur.fetchall()
