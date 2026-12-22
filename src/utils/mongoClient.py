from typing import Any, Optional
import urllib.parse
import pymongo

_clients: dict[tuple[str, str, str], pymongo.MongoClient[Any]] = {}


def get_client(
    dbUsr: Optional[str],
    dbPss: Optional[str],
    dbName: Optional[str],
) -> pymongo.MongoClient[Any]:
    if not dbUsr or not dbPss or not dbName:
        raise ValueError("Database credentials (dbUsr, dbPss, dbName) must be set.")

    key = (str(dbUsr), str(dbPss), str(dbName))
    if key not in _clients:
        usr = urllib.parse.quote_plus(key[0])
        pss = urllib.parse.quote_plus(key[1])
        host = key[2]
        uri = (
            f"mongodb+srv://{usr}:{pss}@{host}.mongodb.net/test"
            "?retryWrites=true&w=majority"
        )
        _clients[key] = pymongo.MongoClient(
            uri,
            serverSelectionTimeoutMS=5000,
            connectTimeoutMS=5000,
            socketTimeoutMS=10000,
        )

    return _clients[key]
