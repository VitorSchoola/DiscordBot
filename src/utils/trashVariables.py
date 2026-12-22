import datetime
from typing import Any, Optional
from pymongo import ReturnDocument
from pymongo.database import Database
from utils.mongoClient import get_client


def connect(
    dbUsr: Optional[str],
    dbPss: Optional[str],
    dbName: Optional[str],
) -> Database[Any]:
    client = get_client(dbUsr, dbPss, dbName)
    db = client.TrashVariables
    return db


def ensureIndexes(db: Database[Any]) -> None:
    for field in ("Name", "Variable_Counter", "God_Counter"):
        try:
            db['posts'].create_index(field, sparse=True)
        except Exception as e:
            print(f"\tCouldn't ensure index '{field}' on TrashVariables.posts. [{e}]")


def addToDb(
    db: Database[Any],
    name: str,
    variable: Any,
    variableTag: str = 'Name',
) -> None:
    post: dict[str, Any] = {
        variableTag: name,
        "Variable": variable,
        "date": datetime.datetime.now()
    }
    posts = db.posts
    posts.insert_one(post).inserted_id
    print(f'\tSaved variable: {variableTag} : {post[variableTag]}')


def deleteFromDb(
    db: Database[Any],
    name: str,
    variableTag: str = 'Name',
) -> int:
    posts = db.posts
    query = {variableTag: name}
    print(f"\tTrying to delete post: {query}")
    result = posts.delete_one(query)
    if result.deleted_count > 0:
        print('\t\t> Successfuly deleted post.')
        return 0
    print(f"\t\t> No such variable: {query[variableTag]}")
    return 1


def getVarFromDb(
    db: Database[Any],
    name: str,
    variableTag: str = 'Name',
) -> Optional[dict[str, Any]]:
    posts = db.posts
    query = {variableTag: name}
    user = posts.find_one(query)
    if (user is not None):
        print("\tDownloading variable:", query[variableTag])
        return user
    else:
        print("\tNo such variable:", query[variableTag])
        return None


def incrementVarInDb(
    db: Database[Any],
    name: str,
    delta: int = 1,
    variableTag: str = 'Name',
) -> int:
    doc = db.posts.find_one_and_update(
        {variableTag: name},
        {
            "$inc": {"Variable": delta},
            "$set": {"date": datetime.datetime.now()},
            "$setOnInsert": {variableTag: name},
        },
        upsert=True,
        return_document=ReturnDocument.AFTER,
    )
    return int(doc["Variable"])


def setVarInDb(
    db: Database[Any],
    name: str,
    value: int,
    variableTag: str = 'Name',
) -> int:
    doc = db.posts.find_one_and_update(
        {variableTag: name},
        {
            "$set": {"Variable": value, "date": datetime.datetime.now()},
            "$setOnInsert": {variableTag: name},
        },
        upsert=True,
        return_document=ReturnDocument.AFTER,
    )
    return int(doc["Variable"])
