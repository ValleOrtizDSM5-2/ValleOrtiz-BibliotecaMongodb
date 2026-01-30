import pymongo
from django.conf import settings
from datetime import datetime

class MongoDBService:
    """Servicio para operaciones avanzadas con MongoDB"""
    
    def __init__(self):
        # Conectar a MongoDB Atlas
        self.client = pymongo.MongoClient(  # Crea cliente de MongoDB
            settings.DATABASES['mongodb']['CLIENT']['host']  # Usa connection string de settings
        )
        self.db = self.client['biblioteca_logs']  # Selecciona base de datos
    
    def registrar_actividad(self, usuario, accion, modelo, objeto_id, detalles, ip):
        """Registra una actividad del usuario"""
        documento = {  # Crea documento JSON
            'usuario': usuario,
            'accion': accion,
            'modelo': modelo,
            'objeto_id': objeto_id,
            'detalles': detalles,  # Puede ser cualquier estructura JSON
            'timestamp': datetime.now(),  # Fecha actual
            'ip_address': ip
        }
        resultado = self.db.logs_actividad.insert_one(documento)  # Inserta en colección
        return str(resultado.inserted_id)  # Retorna ID generado
    
    def obtener_estadisticas_usuario(self, usuario):
        """Obtiene estadísticas agregadas de un usuario"""
        pipeline = [  # Pipeline de agregación de MongoDB
            {'$match': {'usuario': usuario}},  # Filtrar por usuario (WHERE)
            {'$group': {  # Agrupar (GROUP BY)
                '_id': '$accion',  # Agrupar por acción
                'total': {'$sum': 1},  # Contar (COUNT)
                'ultima_vez': {'$max': '$timestamp'}  # Fecha más reciente (MAX)
            }}
        ]
        resultado = self.db.logs_actividad.aggregate(pipeline)  # Ejecuta agregación
        return list(resultado)  # Convierte cursor a lista
    
    def limpiar_logs_antiguos(self, dias=30):
        """Elimina logs más antiguos que X días"""
        from datetime import timedelta
        fecha_limite = datetime.now() - timedelta(days=dias)  # Calcula fecha límite
        
        resultado = self.db.logs_actividad.delete_many({  # Elimina múltiples documentos
            'timestamp': {'$lt': fecha_limite}  # Timestamp menor que fecha_limite
        })
        return resultado.deleted_count  # Retorna cantidad eliminada