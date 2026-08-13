from . import app
import os
import json
import pymongo
from flask import jsonify, request, make_response, abort, url_for  # noqa; F401
from pymongo import MongoClient
from bson import json_util
from pymongo.errors import OperationFailure
from pymongo.results import InsertOneResult
from bson.objectid import ObjectId
import sys

SITE_ROOT = os.path.realpath(os.path.dirname(__file__))
json_url = os.path.join(SITE_ROOT, "data", "songs.json")
songs_list: list = json.load(open(json_url))

# client = MongoClient(
#     f"mongodb://{app.config['MONGO_USERNAME']}:{app.config['MONGO_PASSWORD']}@localhost")
mongodb_service = os.environ.get('MONGODB_SERVICE')
mongodb_username = os.environ.get('MONGODB_USERNAME')
mongodb_password = os.environ.get('MONGODB_PASSWORD')
mongodb_port = os.environ.get('MONGODB_PORT')

print(f'The value of MONGODB_SERVICE is: {mongodb_service}')

if mongodb_service == None:
    app.logger.error('Missing MongoDB server in the MONGODB_SERVICE variable')
    # abort(500, 'Missing MongoDB server in the MONGODB_SERVICE variable')
    sys.exit(1)

if mongodb_username and mongodb_password:
    url = f"mongodb://{mongodb_username}:{mongodb_password}@{mongodb_service}"
else:
    url = f"mongodb://{mongodb_service}"


print(f"connecting to url: {url}")

try:
    client = MongoClient(url)
except OperationFailure as e:
    app.logger.error(f"Authentication error: {str(e)}")

db = client.songs
db.songs.drop()
db.songs.insert_many(songs_list)

def parse_json(data):
    return json.loads(json_util.dumps(data))

######################################################################
# RETURN HEALTH OF THE APP
######################################################################


@app.route("/health")
def health():
    return jsonify(dict(status="OK")), 200

######################################################################
# COUNT THE NUMBER OF SONGS
######################################################################

@app.route("/count")
def count():
    """return length of songs_lists"""
    if songs_list:
        return jsonify(count=len(songs_list)), 200

    return {"message": "Internal server error"}, 500

######################################################################
# GET ALL SONGS
######################################################################
@app.route("/song", methods=["GET"])
def songs():
    result = db.songs.find({})
    result_list = list(result)
    return {"songs": f"{result_list}"}, 200

######################################################################
# GET A SONG
######################################################################


@app.route("/song/<int:id>", methods=["GET"])
def get_song_by_id(id):
    song = db.songs.find_one({"id": id})
    if not song:
       return {"message": "song with id not found"}, 404
    return json_util.dumps(song), 200

######################################################################
# CREATE A SONG
######################################################################
@app.route("/song", methods=["POST"])
def create_song():
    # get data from the json body
    song_in = request.json
    #print(song_in)

    # if the id is already there, return 303 with the URL for the resource
    for song in songs_list:
        print(song["id"])
        if song_in["id"] == song["id"]:
           return {
                "Message": f"song with id {song['id']} already present"
            }, 302
    songs_list.append(song_in)
    #print(songs_list)
    return song_in, 201

######################################################################
# UPDATE A SONG
######################################################################

@app.route("/song/<int:id>", methods=["PUT"])
def update_song(id):
    # get data from the json body
    song_in = request.json
    song = db.songs.find_one({"id": id})
      
    if not song:
       return {"message": "song with id not found"}, 404
     
    changes = {"$set" : song_in}
    result = db.songs.update_one({"id": id}, changes)
    if result.modified_count == 0:
       return {"message":"song found, but nothing updated"}, 200  
    song = db.songs.find_one({"id": id})
    return json_util.dumps(song), 201

######################################################################
# DELETE A SONG
######################################################################
@app.route("/song/<int:id>", methods=["DELETE"])
def delete_song(id):
    result = db.songs.delete_one({"id": id})
    if result.deleted_count == 0:
       return {"message":"song not found"}, 404
    if result.deleted_count == 1:
       return {}, 204 
    
    return {"message": "Internal server error"}, 500
    
######################################################################
# INSERT CODE HERE
######################################################################
