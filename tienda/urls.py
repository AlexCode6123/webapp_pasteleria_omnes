from django.urls import path
from . import views

urlpatterns = [
    # Páginas principales
    path('', views.home, name='home'),
    path('productos/', views.productos, name='productos'),
    path('productos/<int:producto_id>/', views.detalle_producto, name='detalle_producto'),
    path('tortas/<int:torta_id>/', views.detalle_torta, name='detalle_torta'),
    path('contactenos/', views.contacto, name='contacto'),
    path('quienes_somos/', views.quienes_somos, name='aboutus'),
    path('servicios/', views.servicios, name='servicios'),

    # Funcionalidades del carrito
    path('carrito/', views.ver_carrito, name='ver_carrito'),
    path('agregar_producto/<int:producto_id>/', views.agregar_producto, name='agregar_producto'),
    path('agregar_torta/', views.agregar_torta, name='agregar_torta'),
    path('actualizar_carrito/<str:producto_id>/', views.actualizar_carrito, name='actualizar_carrito'),
    path('vaciar_carrito/', views.vaciar_carrito, name='vaciar_carrito'),
    path('total_productos_carrito/', views.total_productos_carrito, name='total_productos_carrito'),
    path('guardar_pedido/', views.guardar_pedido, name='guardar_pedido'),
    path('guardar_entrega/', views.guardar_entrega, name='guardar_entrega'),
    path('fechas_desactivadas/', views.obtener_fechas_desactivadas, name='fechas_desactivadas'),

    # Funcionalidades de pago
    path('iniciar_pago/', views.iniciar_pago, name='pagar'),
    path('confirmar_pago/', views.confirmar_pago, name='confirmar_pago'),

    # Autenticación
    path('login/', views.login_view, name='login'),
    path('register/', views.register_view, name='register'),
    path('logout/', views.logout_view, name='logout'),

    # Otros
    path('precio_tematica/', views.obtener_precio_tematica, name='precio_tematica'),
    path('tematica-ia/', views.tematica_ia, name='tematica_ia'),
    path('descargar-tematica-ia/', views.descargar_tematica_ia, name='descargar_tematica_ia'),

]
