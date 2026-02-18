from django.contrib import admin
from django.contrib.auth.models import User
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import (PerfilUsuario,Producto,Precio_tematica,Tamaño,IngredienteExtra,Sabor,Torta_item,Pedido,PedidoItem,Buzon)
from django.utils.html import format_html

# Registro de modelos en el administrador
@admin.register(Producto)
class ProductoAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'precio', 'descripcion')
    search_fields = ('nombre', 'descripcion')
    list_filter = ('precio',)


# Inline para mostrar los datos adicionales en el perfil
class PerfilUsuarioInline(admin.StackedInline):
    model = PerfilUsuario
    can_delete = False
    verbose_name_plural = "Perfil de Usuario"


# Personalizar la vista del admin de User
class UserAdmin(BaseUserAdmin):
    inlines = (PerfilUsuarioInline,)  # Incluye el perfil en el detalle del usuario

    # Personalizar las columnas que se muestran en la lista de usuarios
    list_display = ('username', 'email', 'telefono', 'direccion', 'is_staff')
    search_fields = ('username', 'email', 'perfil__telefono', 'perfil__direccion')  # Agrega búsqueda por teléfono y dirección
    list_filter = ('is_staff', 'is_superuser', 'is_active')  # Agrega filtros útiles

    def telefono(self, obj):
        """Obtiene el teléfono del perfil del usuario."""
        return obj.perfil.telefono
    telefono.short_description = "Teléfono"

    def direccion(self, obj):
        """Obtiene la dirección del perfil del usuario."""
        return obj.perfil.direccion
    direccion.short_description = "Dirección"


# Desregistrar el modelo User predeterminado y registrar el personalizado
admin.site.unregister(User)
admin.site.register(User, UserAdmin)

# Registro de otros modelos
@admin.register(Precio_tematica)
class PrecioTematicaAdmin(admin.ModelAdmin):
    list_display = ('id', 'precio')
    search_fields = ('id',)


@admin.register(Tamaño)
class TamañoAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'cantidad_personas', 'precio_base')
    search_fields = ('nombre',)


@admin.register(IngredienteExtra)
class IngredienteExtraAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'precio')
    search_fields = ('nombre',)


@admin.register(Sabor)
class SaborAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'descripcion')
    search_fields = ('nombre', 'descripcion')


@admin.register(Torta_item)
class TortaItemAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'sabor')
    search_fields = ('nombre', 'sabor__nombre')
    exclude = ('descripcion', 'imagen')


# Inline para mostrar ítems del pedido dentro del admin de Pedido
class PedidoItemInline(admin.TabularInline):
    model = PedidoItem
    extra = 0
    readonly_fields = (
        'tipo', 'nombre', 'cantidad', 'tamaño', 'sabor', 
        'ingredientes_extra', 'tematica', 'descripcion_tematica', 
        'imagen_tematica', 'imagen_tematica_preview',  
        'precio_unitario', 'total'
    )

    def imagen_tematica_preview(self, obj):
        if obj.imagen_tematica:
            return format_html('<img src="{}" style="width: 150px; height: auto;" />', obj.imagen_tematica.url)
        return "No hay imagen"
    imagen_tematica_preview.short_description = "Vista previa de imagen"


# Admin para gestionar pedidos
@admin.register(Pedido)
class PedidoAdmin(admin.ModelAdmin):
    list_display = ('id', 'usuario', 'metodo_entrega', 'fecha_entrega', 'hora_entrega', 'total', 'creado')
    list_filter = ('metodo_entrega', 'fecha_entrega', 'creado')
    search_fields = ('usuario__username', 'usuario__email', 'direccion', 'telefono')
    readonly_fields = ('usuario', 'direccion', 'telefono', 'correo', 
                       'metodo_entrega', 'fecha_entrega', 'hora_entrega', 'total', 'creado')
    inlines = [PedidoItemInline]


# Admin para gestionar ítems de pedido de manera independiente
@admin.register(PedidoItem)
class PedidoItemAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'cantidad', 'precio_unitario', 'imagen_tematica_preview')
    readonly_fields = ('imagen_tematica_preview',)

    def imagen_tematica_preview(self, obj):
        if obj.imagen_tematica:
            return format_html('<img src="{}" style="width: 150px; height: auto;" />', obj.imagen_tematica.url)
        return "No hay imagen"
    imagen_tematica_preview.short_description = "Vista previa de imagen"


@admin.register(Buzon)
class BuzonAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'email', 'ciudad', 'mensaje')
    search_fields = ('nombre', 'email', 'ciudad')