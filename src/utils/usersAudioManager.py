import datetime
from typing import Any, Optional, Union
from pymongo.database import Database
from utils.mongoClient import get_client


def connect(
    dbUsr: Optional[str],
    dbPss: Optional[str],
    dbName: Optional[str],
) -> Database[Any]:
    client = get_client(dbUsr, dbPss, dbName)
    db = client.AudioUsers
    return db


def addToDb(
    db: Database[Any],
    Name: str,
    AudioStr: bytes,
    nameUser: str = "",
) -> None:
    post: dict[str, Any] = {
        "Name": Name,
        "Audio": AudioStr,
        "nameUser": nameUser,
        "date": datetime.datetime.now(),
    }
    posts = db.posts
    posts.insert_one(post).inserted_id


def getAll(db: Database[Any]) -> None:
    cursor = db['posts'].find({})
    for document in cursor:
        try:
            user = document['Name']
            AudioStr = document['Audio']
            convertStringToAudio(AudioStr, "Audio/Users/", user)
        except Exception as e:
            print(f"\tNot an audio document. Tag: {document.get('tag')}. [{e}]")


def deleteFromDb(db: Database[Any], Name: str) -> int:
    posts = db.posts
    query = {"Name": Name}
    if (posts.find_one(query) is not None):
        print("\tDeleting post:", query["Name"])
        posts.delete_one(query)
        return 0
    else:
        print("\t\tNo need to delete post:", query["Name"])
        return 1


def getAudioFromDb(db: Database[Any], Name: str) -> Union[bytes, int]:
    posts = db.posts
    query = {"Name": Name}
    user = posts.find_one(query)
    if (user is not None):
        print("\t\tDownloading audio:", query["Name"])
        return user["Audio"]
    return -1


def convertAudioToString(AudioName: str) -> bytes:
    with open(AudioName, 'rb') as f:
        return f.read()


def convertStringToAudio(string: bytes, path: str, name: str) -> int:
    print('\t\tConverting', name, 'audio from string to mp3.')
    with open(f'{path}{name}', 'wb') as f:
        f.write(string)
    return 0


def addUser(db: Database[Any], discordName: str) -> None:
    deleteFromDb(db, discordName)
    try:
        audioStr = convertAudioToString(f"Audio/Users/{discordName}")
    except Exception as e:
        print(f"\tInvalid name: {discordName}. [{e}]")
        return

    addToDb(db, discordName, audioStr)
