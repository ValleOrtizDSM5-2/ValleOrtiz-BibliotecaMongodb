from django.urls import path
from . import views

urlpatterns = [
    # Página principal
    path('', views.inicio, name='inicio'),
    
    # CRUD de libros
    path('lista/', views.lista_libros, name='lista_libros'),
    path('detalle/<int:libro_id>/', views.detalle_libro, name='detalle_libro'),
    path('crear/', views.crear_libro, name='crear_libro'),
    path('editar/<int:libro_id>/', views.editar_libro, name='editar_libro'),
    path('eliminar/<int:libro_id>/', views.eliminar_libro, name='eliminar_libro'),
    
    # Dashboard
    path('estadisticas/', views.estadisticas, name='estadisticas'),
]