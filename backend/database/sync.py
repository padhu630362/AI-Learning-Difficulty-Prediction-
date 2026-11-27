import logging

logger = logging.getLogger('mongo_sync')

def init_mongo_sync(app, db):
    """
    Dual-database synchronization is deactivated.
    MongoDB Atlas is the primary and sole active database for EduPredict AI.
    """
    logger.info("MongoDB Atlas is the primary and sole active database. Dual-sync is deactivated.")
