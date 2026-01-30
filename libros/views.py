from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from django.contrib import messages
from .models import Libro  # ← Modelo en MySQL
from .mongo_utils import get_mongo_db  # ← Conexión a MongoDB
from datetime import datetime
from bson import ObjectId
import json

# Obtener conexión a MongoDB
db = get_mongo_db()


# ==========================================
# VISTA 1: Página de Inicio
# ==========================================
def inicio(request):
    """
    Vista principal del sistema.
    Muestra estadísticas generales combinando datos de MySQL y MongoDB.
    """
    # Contar libros en MySQL
    total_libros_mysql = Libro.objects.count()
    
    # Contar documentos de libros en MongoDB
    total_libros_mongo = db.libros.count_documents({})
    
    # Obtener top 5 libros más vistos desde MongoDB
    top_libros = list(db.estadisticas.find().sort('views', -1).limit(5))
    
    # Registrar visita a la página en MongoDB
    db.logs.insert_one({
        'pagina': 'inicio',
        'timestamp': datetime.now(),
        'ip': request.META.get('REMOTE_ADDR', 'unknown')
    })
    
    context = {
        'total_libros_mysql': total_libros_mysql,
        'total_libros_mongo': total_libros_mongo,
        'top_libros': top_libros
    }
    
    return render(request, 'libros/inicio.html', context)


# ==========================================
# VISTA 2: Lista de Libros (CRUD - Read All)
# ==========================================
def lista_libros(request):
    """
    Muestra catálogo completo de libros.
    Datos de MySQL (libro) + Estadísticas de MongoDB (views, préstamos).
    """
    # Obtener todos los libros de MySQL
    libros = Libro.objects.all().order_by('-fecha_publicacion')
    
    # Para cada libro, obtener estadísticas de MongoDB
    libros_con_stats = []
    for libro in libros:
        # Buscar estadísticas en MongoDB por libro_id
        stats = db.estadisticas.find_one({'libro_id': str(libro.id)})
        
        libro_data = {
            'libro': libro,  # Objeto del modelo MySQL
            'views': stats['views'] if stats else 0,
            'prestamos': stats['prestamos'] if stats else 0,
            'calificacion': stats.get('calificacion_promedio', 0.0) if stats else 0.0
        }
        libros_con_stats.append(libro_data)
    
    # Registrar acceso en MongoDB
    db.logs.insert_one({
        'accion': 'lista_libros',
        'timestamp': datetime.now(),
        'total_mostrados': len(libros_con_stats)
    })
    
    context = {'libros_con_stats': libros_con_stats}
    return render(request, 'libros/lista_libros.html', context)


# ==========================================
# VISTA 3: Detalle de un Libro (CRUD - Read One)
# ==========================================
def detalle_libro(request, libro_id):
    """
    Muestra detalles completos de un libro específico.
    Incrementa contador de views en MongoDB.
    """
    # Obtener libro de MySQL
    libro = get_object_or_404(Libro, id=libro_id)
    
    # Obtener/crear estadísticas en MongoDB
    stats = db.estadisticas.find_one({'libro_id': str(libro_id)})
    
    if stats:
        # Incrementar contador de views
        db.estadisticas.update_one(
            {'libro_id': str(libro_id)},
            {'$inc': {'views': 1}}  # $inc incrementa en 1
        )
        views = stats['views'] + 1
        prestamos = stats.get('prestamos', 0)
    else:
        # Crear documento de estadísticas si no existe
        db.estadisticas.insert_one({
            'libro_id': str(libro_id),
            'titulo': libro.titulo,
            'views': 1,
            'prestamos': 0,
            'calificacion_promedio': 0.0,
            'created_at': datetime.now()
        })
        views = 1
        prestamos = 0
    
    # Registrar acceso en logs de MongoDB
    db.logs.insert_one({
        'accion': 'ver_detalle',
        'libro_id': str(libro_id),
        'libro_titulo': libro.titulo,
        'timestamp': datetime.now(),
        'ip': request.META.get('REMOTE_ADDR', 'unknown')
    })
    
    context = {
        'libro': libro,
        'views': views,
        'prestamos': prestamos
    }
    
    return render(request, 'libros/detalle_libro.html', context)


# ==========================================
# VISTA 4: Crear Libro (CRUD - Create)
# ==========================================
def crear_libro(request):
    """
    Formulario para agregar un nuevo libro.
    Guarda en MySQL y crea documento inicial en MongoDB.
    """
    if request.method == 'POST':
        # Obtener datos del formulario
        titulo = request.POST.get('titulo')
        autor = request.POST.get('autor')
        isbn = request.POST.get('isbn')
        fecha_publicacion = request.POST.get('fecha_publicacion')
        precio = request.POST.get('precio')
        stock = request.POST.get('stock', 0)
        descripcion = request.POST.get('descripcion', '')
        
        try:
            # Guardar en MySQL usando Django ORM
            libro = Libro.objects.create(
                titulo=titulo,
                autor=autor,
                isbn=isbn,
                fecha_publicacion=fecha_publicacion,
                precio=precio,
                stock=stock,
                descripcion=descripcion
            )
            
            # Crear documento inicial en MongoDB
            db.libros.insert_one({
                'libro_id': str(libro.id),
                'titulo': titulo,
                'autor': autor,
                'isbn': isbn,
                'fecha_agregado': datetime.now(),
                'metadata': {
                    'precio': float(precio),
                    'stock': int(stock)
                }
            })
            
            # Crear documento de estadísticas en MongoDB
            db.estadisticas.insert_one({
                'libro_id': str(libro.id),
                'titulo': titulo,
                'views': 0,
                'prestamos': 0,
                'calificacion_promedio': 0.0,
                'created_at': datetime.now()
            })
            
            # Registrar en logs
            db.logs.insert_one({
                'accion': 'crear_libro',
                'libro_id': str(libro.id),
                'libro_titulo': titulo,
                'timestamp': datetime.now()
            })
            
            messages.success(request, f'Libro "{titulo}" creado exitosamente')
            return redirect('lista_libros')
            
        except Exception as e:
            messages.error(request, f'Error al crear libro: {str(e)}')
    
    return render(request, 'libros/crear_libro.html')


# ==========================================
# VISTA 5: Editar Libro (CRUD - Update)
# ==========================================
def editar_libro(request, libro_id):
    """
    Formulario para modificar un libro existente.
    Actualiza MySQL y sincroniza cambios con MongoDB.
    """
    libro = get_object_or_404(Libro, id=libro_id)
    
    if request.method == 'POST':
        # Actualizar campos
        libro.titulo = request.POST.get('titulo')
        libro.autor = request.POST.get('autor')
        libro.isbn = request.POST.get('isbn')
        libro.fecha_publicacion = request.POST.get('fecha_publicacion')
        libro.precio = request.POST.get('precio')
        libro.stock = request.POST.get('stock', 0)
        libro.descripcion = request.POST.get('descripcion', '')
        
        try:
            # Guardar en MySQL
            libro.save()
            
            # Actualizar en MongoDB
            db.libros.update_one(
                {'libro_id': str(libro_id)},
                {'$set': {
                    'titulo': libro.titulo,
                    'autor': libro.autor,
                    'isbn': libro.isbn,
                    'metadata.precio': float(libro.precio),
                    'metadata.stock': int(libro.stock),
                    'updated_at': datetime.now()
                }}
            )
            
            # Actualizar título en estadísticas
            db.estadisticas.update_one(
                {'libro_id': str(libro_id)},
                {'$set': {'titulo': libro.titulo}}
            )
            
            # Registrar en logs
            db.logs.insert_one({
                'accion': 'editar_libro',
                'libro_id': str(libro_id),
                'libro_titulo': libro.titulo,
                'timestamp': datetime.now()
            })
            
            messages.success(request, f'Libro "{libro.titulo}" actualizado')
            return redirect('detalle_libro', libro_id=libro_id)
            
        except Exception as e:
            messages.error(request, f'Error al actualizar: {str(e)}')
    
    context = {'libro': libro}
    return render(request, 'libros/editar_libro.html', context)


# ==========================================
# VISTA 6: Eliminar Libro (CRUD - Delete)
# ==========================================
def eliminar_libro(request, libro_id):
    """
    Elimina un libro del sistema.
    Borra de MySQL y archiva en MongoDB para auditoría.
    """
    libro = get_object_or_404(Libro, id=libro_id)
    
    if request.method == 'POST':
        titulo = libro.titulo
        
        try:
            # Archivar en MongoDB antes de eliminar (para auditoría)
            db.libros_eliminados.insert_one({
                'libro_id': str(libro_id),
                'titulo': titulo,
                'autor': libro.autor,
                'isbn': libro.isbn,
                'fecha_eliminacion': datetime.now(),
                'motivo': request.POST.get('motivo', 'No especificado')
            })
            
            # Eliminar de MySQL
            libro.delete()
            
            # Marcar como eliminado en MongoDB (mantener stats)
            db.estadisticas.update_one(
                {'libro_id': str(libro_id)},
                {'$set': {'eliminado': True, 'fecha_eliminacion': datetime.now()}}
            )
            
            # Registrar en logs
            db.logs.insert_one({
                'accion': 'eliminar_libro',
                'libro_id': str(libro_id),
                'libro_titulo': titulo,
                'timestamp': datetime.now()
            })
            
            messages.success(request, f'Libro "{titulo}" eliminado correctamente')
            return redirect('lista_libros')
            
        except Exception as e:
            messages.error(request, f'Error al eliminar: {str(e)}')
    
    context = {'libro': libro}
    return render(request, 'libros/confirmar_eliminacion.html', context)


# ==========================================
# VISTA 7: Estadísticas y Dashboard
# ==========================================
def estadisticas(request):
    """
    Dashboard con métricas y gráficas.
    Combina datos agregados de MySQL y MongoDB.
    """
    # Estadísticas de MySQL
    from django.db.models import Sum
    total_libros = Libro.objects.count()
    total_stock = Libro.objects.aggregate(Sum('stock'))['stock__sum'] or 0
    
    # Estadísticas de MongoDB - Top 10 más vistos
    top_vistos = list(db.estadisticas.find(
        {'eliminado': {'$ne': True}}
    ).sort('views', -1).limit(10))
    
    # Estadísticas de MongoDB - Top 10 más prestados
    top_prestados = list(db.estadisticas.find(
        {'eliminado': {'$ne': True}}
    ).sort('prestamos', -1).limit(10))
    
    # Total de views (suma de todas las visualizaciones)
    pipeline = [
        {'$match': {'eliminado': {'$ne': True}}},
        {'$group': {'_id': None, 'total_views': {'$sum': '$views'}}}
    ]
    total_views_result = list(db.estadisticas.aggregate(pipeline))
    total_views = total_views_result[0]['total_views'] if total_views_result else 0
    
    # Actividad reciente (últimos 20 logs)
    logs_recientes = list(db.logs.find().sort('timestamp', -1).limit(20))
    
    # Registrar acceso al dashboard
    db.logs.insert_one({
        'accion': 'ver_estadisticas',
        'timestamp': datetime.now()
    })
    
    context = {
        'total_libros': total_libros,
        'total_stock': total_stock,
        'total_views': total_views,
        'top_vistos': top_vistos,
        'top_prestados': top_prestados,
        'logs_recientes': logs_recientes
    }
    
    return render(request, 'libros/estadisticas.html', context)