import datetime
import os
import random
from typing import Any, Optional, Union
from pymongo.database import Database
from utils.mongoClient import get_client


def connect(
    dbUsr: Optional[str],
    dbPss: Optional[str],
    dbName: Optional[str],
) -> Database[Any]:
    client = get_client(dbUsr, dbPss, dbName)
    db = client.AudioList
    return db


def ensureIndexes(db: Database[Any]) -> None:
    try:
        db['posts'].create_index("Name", sparse=True)
    except Exception as e:
        print(f"\tCouldn't ensure index on AudioList.posts. [{e}]")


def convertAudioToString(AudioName: str) -> bytes:
    with open(AudioName, 'rb') as f:
        return f.read()


def convertStringToAudio(string: bytes, path: str, name: str) -> int:
    print(f'\tConverting {name} audio from string to mp3.')
    if path:
        os.makedirs(path, exist_ok=True)
    with open(str(path) + str(name), 'wb') as f:
        f.write(string)
    return 0


def getRandomAudio(db: Database[Any]) -> Union[str, int]:
    N = db.posts.count_documents({})
    R = random.randint(0, N - 1)
    randomEle = db.posts.find(
        {}, {"Name": 1, "Creator": 1, 'date': 1}
    ).limit(1).skip(R)
    randomEle = randomEle[0]
    if (randomEle is not None):
        print(f"\tRandomizing audio: {randomEle['Name']}")
        return str(randomEle['Name'])
    else:
        print(f"\tError in element: {randomEle}")
    return -1


def getAudioFromDb(db: Database[Any], Name: str) -> Union[bytes, int]:
    posts = db.posts
    query = {"Name": Name}
    user = posts.find_one(query)
    if (user is not None):
        print(f"\tDownloading audio: {query['Name']}")
        return user["Audio"]
    else:
        print(f"\tNo such file: {query['Name']}")
    return -1


def getAllInfo(db: Database[Any]) -> dict[str, list[Any]]:
    listInfo: dict[str, list[Any]] = dict()
    cursor = db['posts'].find(
        {}, {"Name": 1, "Creator": 1, 'date': 1}
    )
    for document in cursor:
        try:
            audioName = document['Name']
            creator = document['Creator']
            creationTime = document['date']
            listInfo[audioName] = [creator, creationTime]
        except Exception as e:
            print(f'\tException on listAudioManager.getAllInfo [{e}]')

    return listInfo


def getAll(db: Database[Any]) -> dict[str, list[Any]]:
    listInfo: dict[str, list[Any]] = dict()
    cursor = db['posts'].find({})
    for document in cursor:
        try:
            audioName = document['Name']
            AudioStr = document['Audio']
            creator = document['Creator']
            creationTime = document['date']
            convertStringToAudio(AudioStr, "Audio/", audioName)
            listInfo[audioName] = [creator, creationTime]
        except Exception as e:
            print(f'\tException on listAudioManager.getAll [{e}]')

    return listInfo


def addToDb(
    db: Database[Any],
    Name: str,
    AudioStr: bytes,
    author_id: str,
) -> dict[str, Any]:
    post: dict[str, Any] = {
        "Name": Name,
        "Audio": AudioStr,
        'Creator': author_id,
        "date": datetime.datetime.now()
    }
    posts = db.posts
    posts.insert_one(post).inserted_id
    return post


def deleteFromDb(db: Database[Any], Name: str) -> int:
    posts = db.posts
    query = {"Name": Name}
    result = posts.delete_one(query)
    if result.deleted_count > 0:
        print("    Deleting post:", query["Name"])
        return 0
    print("    No such user:", query["Name"])
    return 1
