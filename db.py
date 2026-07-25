"""
db.py
------
MongoDB data-access layer for the Sterling Outsource Solutions (SOS) website.

Two collections are used:
    - "appointments"  : meeting bookings (from the public /appointment form
                         AND from the admin dashboard "Add Appointment" form)
    - "customers"      : contact-form submissions (from the public /contact
                         form AND from the admin dashboard "Add Customer" form)

CONFIGURATION
-------------
Set the connection string via an environment variable before running the app:

    Windows (PowerShell):
        $env:MONGO_URI = "mongodb://localhost:27017"

    Windows (cmd):
        set MONGO_URI=mongodb://localhost:27017

    Mac/Linux:
        export MONGO_URI="mongodb://localhost:27017"

If you're using MongoDB Atlas (cloud, free tier), MONGO_URI will look like:
    mongodb+srv://<username>:<password>@<cluster-url>/?retryWrites=true&w=majority

If MONGO_URI is not set, it defaults to a local MongoDB instance at
mongodb://localhost:27017 -- so if you have MongoDB installed locally and
running, no configuration is needed at all.

The database name defaults to "sos_website" (override with MONGO_DB_NAME).
"""

import os
from dotenv import load_dotenv

load_dotenv()
from datetime import datetime

from bson import ObjectId
from bson.errors import InvalidId
from pymongo import MongoClient, DESCENDING

MONGO_URI = os.environ.get("MONGO_URI", "mongodb://localhost:27017")
DB_NAME = os.environ.get("MONGO_DB_NAME", "sos_website")

_client = None
_db = None


def get_db():
    """Lazily create and cache the MongoDB client/database handle."""
    global _client, _db
    if _db is None:
        _client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
        _db = _client[DB_NAME]
    return _db


def set_client_for_testing(client):
    """Used only by the test-suite to inject a mongomock client instead of
    a real MongoDB connection. Not used in normal app operation."""
    global _client, _db
    _client = client
    _db = client[DB_NAME]


def appointments_collection():
    return get_db()["appointments"]


def customers_collection():
    return get_db()["customers"]


# ---------------------------------------------------------------------------
def _to_public_dict(doc):
    """Convert a Mongo document's ObjectId into a plain string 'id' field
    so it's easy to use in Jinja templates and URLs."""
    if doc is None:
        return None
    doc = dict(doc)
    doc["id"] = str(doc.pop("_id"))
    return doc


def _safe_object_id(id_str):
    try:
        return ObjectId(id_str)
    except (InvalidId, TypeError):
        return None


# ===================== APPOINTMENTS =====================

def list_appointments():
    docs = appointments_collection().find().sort("created_at", DESCENDING)
    return [_to_public_dict(d) for d in docs]


def get_appointment(apt_id):
    oid = _safe_object_id(apt_id)
    if oid is None:
        return None
    return _to_public_dict(appointments_collection().find_one({"_id": oid}))


def create_appointment(data: dict) -> str:
    payload = dict(data)
    payload["created_at"] = datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")
    result = appointments_collection().insert_one(payload)
    return str(result.inserted_id)


def update_appointment(apt_id, data: dict) -> bool:
    oid = _safe_object_id(apt_id)
    if oid is None:
        return False
    result = appointments_collection().update_one({"_id": oid}, {"$set": dict(data)})
    return result.matched_count > 0


def delete_appointment(apt_id) -> bool:
    oid = _safe_object_id(apt_id)
    if oid is None:
        return False
    result = appointments_collection().delete_one({"_id": oid})
    return result.deleted_count > 0


# ===================== CUSTOMERS (contact-form submissions) =====================

def list_customers():
    docs = customers_collection().find().sort("created_at", DESCENDING)
    return [_to_public_dict(d) for d in docs]


def get_customer(cust_id):
    oid = _safe_object_id(cust_id)
    if oid is None:
        return None
    return _to_public_dict(customers_collection().find_one({"_id": oid}))


def create_customer(data: dict) -> str:
    payload = dict(data)
    payload["created_at"] = datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")
    result = customers_collection().insert_one(payload)
    return str(result.inserted_id)


def update_customer(cust_id, data: dict) -> bool:
    oid = _safe_object_id(cust_id)
    if oid is None:
        return False
    result = customers_collection().update_one({"_id": oid}, {"$set": dict(data)})
    return result.matched_count > 0


def delete_customer(cust_id) -> bool:
    oid = _safe_object_id(cust_id)
    if oid is None:
        return False
    result = customers_collection().delete_one({"_id": oid})
    return result.deleted_count > 0
