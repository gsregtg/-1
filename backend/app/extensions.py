from flask_sqlalchemy import SQLAlchemy
from flask_jwt_extended import JWTManager
from flask_cors import CORS
from neo4j import GraphDatabase
import os

db = SQLAlchemy()
jwt = JWTManager()
cors = CORS()

class Neo4jDriver:
    def __init__(self):
        self._driver = None

    def init_driver(self, uri, user, password):
        self._driver = GraphDatabase.driver(uri, auth=(user, password))

    def close(self):
        if self._driver:
            self._driver.close()
            
    def get_session(self):
        return self._driver.session()

neo4j_driver = Neo4jDriver()
