# Django Imports
from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse, HttpResponseNotAllowed, HttpResponse
from django.views.decorators.csrf import csrf_protect, csrf_exempt
from django.views.decorators.cache import never_cache
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.core.serializers.json import DjangoJSONEncoder

# Transbank SDK Imports
from transbank.webpay.webpay_plus.transaction import Transaction, WebpayOptions
from transbank.common.integration_type import IntegrationType
from transbank.error.transaction_commit_error import TransactionCommitError
from transbank.error.transbank_error import TransbankError

# Local Models and Forms
from .forms import RegistroUsuarioForm, CakeForm, BuzonForm
from .models import (Torta_item, Tamaño, IngredienteExtra, Sabor, Precio_tematica,
                     Producto, Pedido, PedidoItem, PerfilUsuario, Buzon)

# Standard Library Imports
import json
import uuid
from decimal import Decimal
from django.utils import timezone

# Tematica ia
from django.conf import settings
from django.core.mail import send_mail
import openai
import requests
import os
from datetime import datetime
from datetime import datetime
from django.core.exceptions import ValidationError
from django.db.models import Count
from datetime import datetime, timedelta
from django.core.files.storage import default_storage
from django.core.files.base import ContentFile
from django.conf import settings
#NUEVO (IA)
from openai import OpenAI

def home(request):
    carrito = request.session.get('carrito', {})
    total_productos = sum(item['cantidad'] for item in carrito.values())  # Contar productos

    return render(request, 'landing/home.html', {
        'total_productos': total_productos  # Pasar total de productos al template
    })

def quienes_somos(request):
    return render(request, 'landing/quienes_somos.html')

def contacto(request):
    if request.method == "POST":
        form = BuzonForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "¡Tu mensaje ha sido enviado exitosamente!")
            return redirect('contacto')  # Redirigir a la misma vista después de enviar
        else:
            messages.error(request, "Hubo un error al enviar el formulario.")
    else:
        form = BuzonForm()

    return render(request, 'landing/contacto.html', {'form': form})


@login_required(login_url='/login/')
def servicios(request):
    return render(request, 'landing/servicios.html')

def tematica_ia(request):
    return render(request, 'landing/tematica_ia.html')


@login_required(login_url='/login/')
def productos(request):
    productos = Producto.objects.all()
    tortas = Torta_item.objects.all()
    carrito = request.session.get('carrito', {})
    total_productos = sum(item['cantidad'] for item in carrito.values())
    
    return render(request, 'landing/productos.html', {
        'productos': productos,
        'tortas': tortas,
        'total_productos': total_productos,  # Esto es importante para actualizar el contador de productos
    })

def obtener_precio_tematica(request):
    precio_tematica = Precio_tematica.objects.first()
    if precio_tematica:
        return JsonResponse({'success': True, 'precio': precio_tematica.precio})
    return JsonResponse({'success': False, 'precio': 0})



#PAGOS



def iniciar_pago(request):
    try:
        # Obtener el carrito desde la sesión
        carrito = request.session.get('carrito', {})
        if not carrito:
            messages.error(request, "El carrito está vacío. No se puede iniciar el pago.")
            return redirect('ver_carrito')

        # Calcular el total del carrito
        total_carrito = sum(item['cantidad'] * item['precio'] for item in carrito.values())
        if total_carrito <= 0:
            messages.error(request, "El monto del carrito no es válido para el pago.")
            return redirect('ver_carrito')

        # Configuración del SDK de Transbank en modo integración
        commerce_code = '597055555532'
        api_key = '579B532A7440BB0C9079DED94D31EA1615BACEB56610332264630D42D0A36B1C'

        tx = Transaction(WebpayOptions(
            commerce_code=commerce_code,
            api_key=api_key,
            integration_type=IntegrationType.TEST  # Modo de pruebas
        ))

        # Generar un identificador único y corto para buy_order
        buy_order = f"order_{uuid.uuid4().hex[:16]}"  # Trunca el UUID a 16 caracteres

        # Crear la transacción
        response = tx.create(
            buy_order=buy_order,
            session_id=str(request.user.id) if request.user.is_authenticated else "guest_session",
            amount=total_carrito,
            return_url="http://127.0.0.1:8000/confirmar_pago/" #Cambiar 192.168.x.x en vez de localhost #Según corresponda
        )

        # Redirige al usuario a la URL de Webpay para completar el pago
        return redirect(response['url'] + '?token_ws=' + response['token'])

    except TransbankError as e:
        # Manejar errores de Transbank
        messages.error(request, f"Error al iniciar el pago: {str(e)}")
        return redirect('ver_carrito')

    except Exception as e:
        # Manejo genérico de excepciones
        messages.error(request, "Ocurrió un error inesperado al iniciar el pago.")
        return redirect('ver_carrito')




@login_required
def confirmar_pago(request):
    token = request.GET.get('token_ws')

    # Configuración de Transbank
    tx = Transaction(WebpayOptions(
        commerce_code='597055555532',
        api_key='579B532A7440BB0C9079DED94D31EA1615BACEB56610332264630D42D0A36B1C',
        integration_type=IntegrationType.TEST  # Modo de integración
    ))

    try:
        # Confirmar el pago con Transbank
        response = tx.commit(token)

        if response['status'] == 'AUTHORIZED':
            # Asegurar que el usuario tenga un perfil
            if not hasattr(request.user, 'perfil'):
                PerfilUsuario.objects.create(user=request.user, telefono="", direccion="")

            # Obtener datos del perfil del usuario
            perfil = request.user.perfil
            carrito = request.session.get('carrito', {})
            metodo_entrega = request.session.get('metodo_entrega', None)
            fecha_entrega = request.session.get('fecha_entrega', None)
            hora_entrega = request.session.get('hora_entrega', None)

            # Validar formato de fecha en `YYYY-MM-DD`
            if fecha_entrega:
                try:
                    fecha_entrega = datetime.strptime(fecha_entrega, '%Y-%m-%d').date()
                except ValueError:
                    raise ValidationError("Formato de fecha inválido. Debe estar en formato YYYY-MM-DD.")

            # Crear el pedido
            pedido = Pedido.objects.create(
                usuario=request.user,
                metodo_entrega=metodo_entrega,
                direccion=perfil.direccion,
                telefono=perfil.telefono,
                correo=request.user.email,
                fecha_entrega=fecha_entrega,
                hora_entrega=hora_entrega,
                total=response['amount'],
            )

            # Crear ítems del pedido
            for key, item in carrito.items():
                # Manejo de imagen temática
                imagen_tematica_path = item.get('imagen_tematica')
                if imagen_tematica_path:
                    try:
                        # Convertir la ruta relativa a un archivo compatible con `ImageField`
                        full_path = os.path.join(settings.MEDIA_ROOT, imagen_tematica_path.replace(settings.MEDIA_URL, ''))
                        if os.path.exists(full_path):
                            with open(full_path, 'rb') as f:
                                content_file = ContentFile(f.read(), name=os.path.basename(full_path))
                        else:
                            content_file = None
                    except Exception as e:
                        content_file = None  # Si ocurre algún error, no se asignará la imagen
                else:
                    content_file = None

                # Crear el ítem del pedido
                PedidoItem.objects.create(
                    pedido=pedido,
                    tipo=item['tipo'],
                    nombre=item['nombre'],
                    cantidad=item['cantidad'],
                    tamaño=item.get('tamaño', ''),
                    sabor=item.get('sabor', ''),
                    ingredientes_extra=", ".join(item.get('ingredientes_extra', [])),
                    tematica=item.get('tematica', ''),
                    descripcion_tematica=item.get('descripcion_tematica', ''),
                    imagen_tematica=content_file,  # Asignar el archivo de la imagen temática
                    precio_unitario=item['precio'],
                    total=item['total_producto'],
                )

            # Vaciar carrito
            request.session['carrito'] = {}
            request.session.modified = True

            # Mensaje de éxito
            messages.success(request, f"¡Pago exitoso! Monto pagado: ${response['amount']}")
        else:
            messages.error(request, f"Error al confirmar el pago: {response['status']}")

    except TransactionCommitError as e:
        messages.error(request, f"Error al confirmar el pago: {str(e)}")
    except Exception as e:
        messages.error(request, f"Ocurrió un error: {str(e)}")

    return redirect('home')



#PEDIDO


@csrf_exempt
def guardar_entrega(request):
    """
    Guarda la información de la entrega y valida si el día tiene menos de 8 pedidos.
    """
    if request.method == 'POST':
        try:
            datos = json.loads(request.body)
            metodo_entrega = datos.get('metodo_entrega')
            fecha_entrega = datos.get('fecha_entrega')  # Formato esperado: YYYY-MM-DD
            hora_entrega = datos.get('hora_entrega')

            # Validar que los datos no estén vacíos
            if not metodo_entrega or not fecha_entrega or not hora_entrega:
                return JsonResponse({'success': False, 'error': 'Todos los campos son obligatorios'})

            # Validar si la fecha tiene menos de 8 pedidos
            pedidos_en_fecha = Pedido.objects.filter(fecha_entrega=fecha_entrega).count()
            if pedidos_en_fecha >= 8:
                return JsonResponse({'success': False, 'error': 'Esta fecha ya tiene el límite de 8 pedidos'})

            # Guardar los datos en la sesión
            request.session['metodo_entrega'] = metodo_entrega
            request.session['fecha_entrega'] = fecha_entrega
            request.session['hora_entrega'] = hora_entrega
            request.session.modified = True

            return JsonResponse({'success': True, 'message': 'Datos guardados correctamente'})
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)})
    return JsonResponse({'success': False, 'error': 'Método no permitido'})




def guardar_pedido(request, user, carrito, metodo_entrega, fecha_entrega, hora_entrega, total_pago):
    # Verificar si el usuario tiene un perfil asociado
    perfil, created = PerfilUsuario.objects.get_or_create(
        user=user,
        defaults={"direccion": "Sin dirección", "telefono": "Sin teléfono"}
    )

    direccion = perfil.direccion
    telefono = perfil.telefono
    correo = user.email

    # Crear el pedido
    pedido = Pedido.objects.create(
        usuario=user,
        metodo_entrega=metodo_entrega,
        direccion=direccion,
        telefono=telefono,
        correo=correo,
        fecha_entrega=fecha_entrega,
        hora_entrega=hora_entrega,
        total=total_pago,
    )

    # Crear los ítems del pedido
    for key, item in carrito.items():
        PedidoItem.objects.create(
            pedido=pedido,
            tipo=item.get('tipo', 'Producto'),
            nombre=item.get('nombre', 'Sin nombre'),
            cantidad=item.get('cantidad', 1),
            tamaño=item.get('tamaño', ''),
            sabor=item.get('sabor', ''),
            ingredientes_extra=", ".join(item.get('ingredientes_extra', [])),
            tematica=item.get('tematica', ''),
            descripcion_tematica=item.get('descripcion_tematica', ''),
            imagen_tematica=item.get('imagen_tematica', ''),
            precio_unitario=item.get('precio', 0),
            total=item.get('total_producto', 0),
        )

    return pedido



# CARRITO



@csrf_protect
def agregar_producto(request, producto_id):
    if request.method == 'POST':
        carrito = request.session.get('carrito', {})
        producto = get_object_or_404(Producto, id=producto_id)

        if str(producto_id) not in carrito:
            carrito[str(producto_id)] = {
                'tipo': 'producto',
                'nombre': producto.nombre,
                'cantidad': 1,
                'precio': float(producto.precio),
                'total_producto': float(producto.precio),
            }
        else:
            carrito[str(producto_id)]['cantidad'] += 1
            carrito[str(producto_id)]['total_producto'] = (
                carrito[str(producto_id)]['cantidad'] * carrito[str(producto_id)]['precio']
            )

        request.session['carrito'] = carrito
        return JsonResponse({'success': True, 'total_productos': sum(item['cantidad'] for item in carrito.values())})

    return HttpResponseNotAllowed(['POST'])



@csrf_protect
def agregar_torta(request):
    if request.method == 'POST':
        carrito = request.session.get('carrito', {})

        # Datos enviados desde el formulario
        tamaño_id = request.POST.get('tamaño_id')
        sabor_id = request.POST.get('sabor_id')
        ingredientes_extra = json.loads(request.POST.get('ingredientes_extra', '[]'))  # Convertir de JSON a lista
        tematica = request.POST.get('tematica') == 'true'
        descripcion_tematica = request.POST.get('descripcion_tematica', '')
        imagen_tematica = request.FILES.get('imagen_tematica', None)

        # Validar datos
        tamaño = get_object_or_404(Tamaño, id=tamaño_id)
        sabor = get_object_or_404(Sabor, id=sabor_id)

        precio_base = float(tamaño.precio_base)
        # Calcular precio de ingredientes extra
        precio_ingredientes = sum(
            float(get_object_or_404(IngredienteExtra, id=extra_id).precio) for extra_id in ingredientes_extra
        )
        precio_tematica = 5000.0 if tematica else 0.0  # Precio de la temática
        precio_total = precio_base + precio_ingredientes + precio_tematica

        # Generar clave única para la torta
        clave = f"torta-{tamaño_id}-{sabor_id}-{'-'.join(map(str, ingredientes_extra))}-{tematica}"

        # Guardar la imagen temática en el sistema de archivos
        imagen_tematica_path = None
        if imagen_tematica:
            # Generar un nombre único para la imagen
            filename = f"tematica_{clave}_{imagen_tematica.name}"
            filepath = os.path.join('tematicas/', filename)

            # Guardar el archivo en el sistema de almacenamiento de Django
            saved_path = default_storage.save(filepath, ContentFile(imagen_tematica.read()))
            imagen_tematica_path = saved_path  # Solo guarda el path relativo

        # Agregar al carrito
        if clave not in carrito:
            carrito[clave] = {
                'tipo': 'torta',
                'nombre': f"Torta personalizada ({tamaño.nombre})",
                'tamaño': tamaño.nombre,
                'sabor': sabor.nombre,
                'ingredientes_extra': [
                    get_object_or_404(IngredienteExtra, id=extra_id).nombre for extra_id in ingredientes_extra
                ],
                'tematica': 'Sí' if tematica else 'No',
                'descripcion_tematica': descripcion_tematica if tematica else None,
                'imagen_tematica': imagen_tematica_path,  # Guardar la ruta de la imagen
                'cantidad': 1,
                'precio': round(precio_total, 2),
                'total_producto': round(precio_total, 2),
            }
        else:
            # Incrementar cantidad si la torta ya existe
            carrito[clave]['cantidad'] += 1
            carrito[clave]['total_producto'] = round(
                carrito[clave]['cantidad'] * carrito[clave]['precio'], 2
            )

        # Guardar el carrito en la sesión
        request.session['carrito'] = carrito
        return JsonResponse({'success': True, 'total_productos': sum(item['cantidad'] for item in carrito.values())})

    return HttpResponseNotAllowed(['POST'])


@csrf_protect
@login_required
def ver_carrito(request):
    if request.method == 'POST':
        # Capturar datos del formulario de fecha, hora y método de entrega
        metodo_entrega = request.POST.get('metodo_entrega')
        fecha_entrega = request.POST.get('fecha_entrega')
        hora_entrega = request.POST.get('hora_entrega')

        # Validar que los campos no estén vacíos
        if not metodo_entrega or not fecha_entrega or not hora_entrega:
            messages.error(request, "Por favor completa todos los campos de entrega.")
            return redirect('ver_carrito')

        try:
            # Validar y convertir la fecha al formato correcto
            fecha_entrega = datetime.strptime(fecha_entrega, '%d-%m-%Y').strftime('%Y-%m-%d')
        except ValueError:
            messages.error(request, "El formato de la fecha es inválido. Usa el formato DD-MM-YYYY.")
            return redirect('ver_carrito')

        # Guardar en la sesión
        request.session['metodo_entrega'] = metodo_entrega
        request.session['fecha_entrega'] = fecha_entrega
        request.session['hora_entrega'] = hora_entrega
        request.session.modified = True

        messages.success(request, "Método de entrega y horario guardados correctamente.")
        return redirect('ver_carrito')

    # Obtener datos del carrito y de la sesión
    carrito = request.session.get('carrito', {})
    total = sum(item['total_producto'] for item in carrito.values())
    total_productos = sum(item['cantidad'] for item in carrito.values())

    # Renderizar la vista del carrito
    return render(request, 'carrito/carrito.html', {
        'carrito': carrito,
        'total': total,
        'total_productos': total_productos,
        'metodo_entrega': request.session.get('metodo_entrega', 'retiro'),
        'fecha_entrega': request.session.get('fecha_entrega', ''),
        'hora_entrega': request.session.get('hora_entrega', ''),
    })


@csrf_protect
def actualizar_carrito(request, producto_id):
    carrito = request.session.get('carrito', {})
    data = json.loads(request.body)
    accion = data.get('accion')

    if str(producto_id) in carrito:
        if accion == 'sumar':
            carrito[str(producto_id)]['cantidad'] += 1
        elif accion == 'restar' and carrito[str(producto_id)]['cantidad'] > 1:
            carrito[str(producto_id)]['cantidad'] -= 1

        carrito[str(producto_id)]['total_producto'] = (
            carrito[str(producto_id)]['precio'] * carrito[str(producto_id)]['cantidad']
        )

    request.session['carrito'] = carrito
    total_carrito = sum(item['total_producto'] for item in carrito.values())
    total_productos = sum(item['cantidad'] for item in carrito.values())

    return JsonResponse({
        'success': True,
        'nueva_cantidad': carrito[str(producto_id)]['cantidad'],
        'total_producto': carrito[str(producto_id)]['total_producto'],
        'total_carrito': total_carrito,
        'total_productos': total_productos,
    })

def vaciar_carrito(request):
    if 'carrito' in request.session:
        del request.session['carrito']
    request.session.modified = True
    return redirect('ver_carrito')

    
    
# Función para obtener las fechas desactivadas (frontend)
def obtener_fechas_desactivadas(request):
    """
    Devuelve una lista de fechas que ya tienen 8 pedidos.
    """
    pedidos_por_dia = Pedido.objects.values('fecha_entrega').annotate(count=Count('id')).filter(count__gte=8)
    fechas_desactivadas = [pedido['fecha_entrega'].strftime('%Y-%m-%d') for pedido in pedidos_por_dia]
    return JsonResponse({'fechas_desactivadas': fechas_desactivadas})



#LOGIN / REGISTER



#Login 
@never_cache
def login_view(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            login(request, user)
            if user.is_superuser:
                return redirect('/admin/')
            else:
                messages.success(request, f'Bienvenido, {user.username}')
                return redirect('/')
        else:
            messages.error(request, 'Usuario o contraseña incorrectos')
            return redirect('login')
    return render(request, 'login/login.html')

# Vista para el registro
def register_view(request):
    if request.method == 'POST':
        form = RegistroUsuarioForm(request.POST)
        if form.is_valid():
            form.save()
            # Mensaje de éxito al redirigir al login
            messages.success(request, 'Usuario registrado con éxito. Por favor, inicia sesión.')
            return redirect('login')  # Redirige al login
        else:
            messages.error(request, 'Error en el registro. Por favor, verifica los datos ingresados.')
    else:
        form = RegistroUsuarioForm()
    
    return render(request, 'login/register.html', {'form': form})

# Vista para el logout
def logout_view(request):
    logout(request)
    messages.info(request, 'Has cerrado sesión.')
    return redirect('/')



# PRODUCTOS / TORTAS


def detalle_producto(request, producto_id):
    producto = get_object_or_404(Producto, id=producto_id)
    return render(request, 'landing/detalle_producto.html', {'producto': producto})

def detalle_torta(request, torta_id):
    # Obtener la torta seleccionada
    torta = get_object_or_404(Torta_item, id=torta_id)

    # Obtener todas las opciones para la personalización
    tamaños = Tamaño.objects.all()
    tamaños_json = json.dumps(
        [
            {
                'id': tamaño.id,
                'src': tamaño.modelo_3d,  # Ruta del modelo 3D
                'title': f"{tamaño.nombre} - {tamaño.cantidad_personas} personas",
                'precio': float(tamaño.precio_base),  # Asegura que el precio sea un decimal adecuado
            }
            for tamaño in tamaños
        ],
        cls=DjangoJSONEncoder
    )
    ingredientes_extra = IngredienteExtra.objects.all()
    sabores = Sabor.objects.all()

    # Obtener el precio de la temática desde la configuración
    config_precio_tematica = Precio_tematica.objects.first()
    precio_tematica = config_precio_tematica.precio if config_precio_tematica else 0

    # Renderizar la plantilla con el contexto necesario
    return render(request, 'landing/detalle_torta.html', {
        'torta': torta,
        'tamaños': tamaños,
        'tamaños_json': tamaños_json,
        'ingredientes_extra': ingredientes_extra,
        'sabores': sabores,
        'precio_tematica': precio_tematica
    })

def total_productos_carrito(request):
    carrito = request.session.get('carrito', {})
    total_productos = sum(item['cantidad'] for item in carrito.values())

    return JsonResponse({
        'success': True,
        'total_productos': total_productos
    })



#TEMATICA IA



# Configuración de la API de OpenAI
client = OpenAI(api_key=settings.OPENAI_API_KEY)


def tematica_ia(request):
    image_url = None
    order_sent = False

    if request.method == 'POST':
        form = CakeForm(request.POST)
        
        if 'regenerate' in request.POST:  # Regenerar la imagen
            try:
                # Utiliza la última descripción o algo fijo si deseas
                description = "Torta aleatoria con decoración personalizada."
                response = openai.Image.create(
                    prompt=description,
                    n=1,
                    size="512x512"
                )
                image_url = response['data'][0]['url']

                # Descargar y guardar la imagen localmente
                img_data = requests.get(image_url).content
                image_path = os.path.join(settings.MEDIA_ROOT, 'generated_cake.png')
                with open(image_path, 'wb') as handler:
                    handler.write(img_data)
            except Exception as e:
                return render(request, 'landing/tematica_ia.html', {
                    'form': CakeForm(),
                    'error': f"Error generando la imagen: {e}"
                })

        elif form.is_valid():  # Generar imagen inicial
            description = (
                f"Torta con forma de {form.cleaned_data['shape']}, "
                f"color {form.cleaned_data['color']}, con decoraciones de {form.cleaned_data['decorations']}."
            )
            try:
                response = client.images.generate(
                    prompt=description,
                    n=1,
                    size="512x512"
                )
                image_url = response['data'][0]['url']
                img_data = requests.get(image_url).content
                image_path = os.path.join(settings.MEDIA_ROOT, 'generated_cake.png')
                with open(image_path, 'wb') as handler:
                    handler.write(img_data)
            except Exception as e:
                return render(request, 'landing/tematica_ia.html', {
                    'form': form,
                    'error': f"Error generando la imagen: {e}"
                })
        elif 'image_url' in request.POST:  # Enviar pedido
            image_url = request.POST.get('image_url')
            try:
                send_mail(
                    'Nuevo Pedido de Torta Personalizada',
                    f'Un nuevo pedido de torta ha sido realizado. Aquí está la imagen: {image_url}',
                    'tu_email@gmail.com',
                    ['email_del_pastelero@gmail.com'],
                )
                order_sent = True
            except Exception as e:
                return render(request, 'landing/tematica_ia.html', {
                    'form': form,
                    'error': f"Error enviando el pedido: {e}"
                })
    else:
        form = CakeForm()

    return render(request, 'landing/tematica_ia.html', {
        'form': form,
        'image_url': image_url,
        'order_sent': order_sent,
    })



def descargar_tematica_ia(request):
    """
    Vista para descargar la imagen generada.
    """
    file_path = os.path.join(settings.MEDIA_ROOT, 'generated_cake.png')

    if os.path.exists(file_path):
        with open(file_path, 'rb') as file:
            response = HttpResponse(file.read(), content_type="image/png")
            response['Content-Disposition'] = 'attachment; filename="generated_cake.png"'
            return response
    else:
        return HttpResponse("La imagen solicitada no existe.", status=404)
