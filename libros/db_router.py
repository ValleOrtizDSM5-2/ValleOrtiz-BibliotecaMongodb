class MongoDBRouter:
    """
    Router para dirigir ciertos modelos a MongoDB
    y otros a MySQL (base de datos por defecto)
    """
    
    # Lista de modelos que deben usar MongoDB
    mongodb_models = ['LogActividad', 'EstadisticaLibro']  # Modelos que van a MongoDB
    
    def db_for_read(self, model, **hints):
        """Determina qué base de datos usar para lectura"""
        if model.__name__ in self.mongodb_models:  # Si el modelo está en la lista
            return 'mongodb'  # Usa MongoDB para leer
        return 'default'  # Usa MySQL por defecto
    
    def db_for_write(self, model, **hints):
        """Determina qué base de datos usar para escritura"""
        if model.__name__ in self.mongodb_models:
            return 'mongodb'  # Escribe en MongoDB
        return 'default'  # Escribe en MySQL
    
    def allow_relation(self, obj1, obj2, **hints):
        """Permite relaciones solo dentro de la misma BD"""
        db1 = self.db_for_read(obj1.__class__)  # Base de datos del objeto 1
        db2 = self.db_for_read(obj2.__class__)  # Base de datos del objeto 2
        return db1 == db2  # Solo permite si están en la misma BD
    
    def allow_migrate(self, db, app_label, model_name=None, **hints):
        """Controla qué migraciones se aplican a cada BD"""
        if db == 'mongodb':
            return False  # MongoDB no necesita migraciones
        return True  # MySQL sí necesita migraciones