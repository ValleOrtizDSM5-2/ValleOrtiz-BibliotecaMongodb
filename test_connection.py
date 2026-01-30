from pymongo import MongoClient
from pymongo.errors import ConnectionFailure
import sys

# ⚠️ REEMPLAZA con tu connection string real:
MONGO_URI = "mongodb+srv://biblioteca_admin:Biblioteca2026!@bibliotecacluster.rjefbyi.mongodb.net/?appName=BibliotecaCluster"

print("🔍 Intentando conectar a MongoDB Atlas...")
print(f"📡 URI: {MONGO_URI[:50]}...")

try:
    # Crear cliente con timeout de 5 segundos
    client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
    
    # Forzar conexión (lazy connection por defecto)
    server_info = client.server_info()
    
    print("✅ ¡CONEXIÓN EXITOSA!")
    print(f"📊 MongoDB Version: {server_info['version']}")
    print(f"🗄️ Bases de datos: {client.list_database_names()}")
    
    # Probar escritura
    db = client['biblioteca_logs']
    test_collection = db['test']
    result = test_collection.insert_one({'test': 'Conexión exitosa', 'timestamp': '2026-01-20'})
    print(f"✅ Documento de prueba insertado con ID: {result.inserted_id}")
    
    # Limpiar test
    test_collection.delete_one({'_id': result.inserted_id})
    print("🧹 Documento de prueba eliminado")
    
    print("\n🎉 ¡Todo funciona correctamente! Puedes continuar con Django.")
    
except ConnectionFailure as e:
    print(f"❌ ERROR DE CONEXIÓN: {e}")
    print("\n🔧 POSIBLES SOLUCIONES:")
    print("   1. Verifica tu connection string (usuario, contraseña)")
    print("   2. Revisa Network Access en Atlas (IP whitelist)")
    print("   3. Verifica que el cluster esté 'Active' (no 'Paused')")
    sys.exit(1)

except Exception as e:
    print(f"❌ ERROR: {e}")
    sys.exit(1)

finally:
    client.close()
    print("🔌 Conexión cerrada")