from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver

class Producto(models.Model):
    nombre = models.CharField(max_length=100)
    precio = models.DecimalField(max_digits=10, decimal_places=2)
    descripcion = models.TextField()
    imagen = models.ImageField(upload_to='productos/')

    def __str__(self):
        return self.nombre

    def precio_formateado(self):
        return f"${int(self.precio):,}".replace(",", ".")


class PerfilUsuario(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="perfil")
    telefono = models.CharField(max_length=15)
    direccion = models.TextField()

    def __str__(self):
        return f"Perfil de {self.user.username}"



class Precio_tematica(models.Model):
    precio = models.DecimalField(max_digits=10, decimal_places=2, default=0.0)

    def __str__(self):
        return f"${self.precio}"


class Tematica(models.Model):
    descripcion = models.CharField(max_length=100, blank=True, null=True)
    imagen = models.ImageField(upload_to='tematicas/', blank=True, null=True)
    precio = models.ForeignKey(Precio_tematica, on_delete=models.CASCADE, null=True, blank=True)

    def __str__(self):
        return f"Temática ({self.descripcion or 'Sin descripción'})"

    def obtener_precio(self):
        return self.precio.precio if self.precio else 0


class Tamaño(models.Model):
    nombre = models.CharField(max_length=50)
    cantidad_personas = models.IntegerField()
    precio_base = models.DecimalField(max_digits=10, decimal_places=2)
    modelo_3d = models.CharField(max_length=100)

    def __str__(self):
        return f"{self.nombre} ({self.cantidad_personas} personas)"


class IngredienteExtra(models.Model):
    nombre = models.CharField(max_length=50)
    precio = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return self.nombre


class Sabor(models.Model):
    nombre = models.CharField(max_length=50)
    imagen = models.ImageField(upload_to='sabores/', null=True, blank=True)
    descripcion = models.TextField(null=True, blank=True)

    def __str__(self):
        return self.nombre


class Torta(models.Model):
    nombre = models.CharField(max_length=100, null=True, blank=True)
    descripcion = models.TextField(null=True, blank=True)
    tamaño = models.ForeignKey(Tamaño, on_delete=models.CASCADE)
    ingredientes_extra = models.ManyToManyField(IngredienteExtra, blank=True)
    sabor = models.ForeignKey(Sabor, on_delete=models.CASCADE)
    tematica = models.ForeignKey(Tematica, on_delete=models.SET_NULL, null=True, blank=True)

    def calcular_precio(self):
        precio_total = self.tamaño.precio_base
        for ingrediente in self.ingredientes_extra.all():
            precio_total += ingrediente.precio
        if self.tematica:
            precio_total += self.tematica.obtener_precio()
        return precio_total

    def __str__(self):
        return self.nombre or "Torta personalizada"


class Torta_item(models.Model):
    nombre = models.CharField(max_length=100)
    descripcion = models.TextField(null=True, blank=True)
    imagen = models.ImageField(upload_to='productos/', null=True, blank=True)
    sabor = models.ForeignKey(Sabor, on_delete=models.CASCADE)

    def __str__(self):
        return self.nombre

    def save(self, *args, **kwargs):
        if not self.imagen and self.sabor.imagen:
            self.imagen = self.sabor.imagen
        if not self.descripcion and self.sabor.descripcion:
            self.descripcion = self.sabor.descripcion
        super().save(*args, **kwargs)


class Pedido(models.Model):
    usuario = models.ForeignKey(User, on_delete=models.CASCADE)
    metodo_entrega = models.CharField(max_length=50, null=True, blank=True)  # Permitir nulo
    direccion = models.TextField(null=True, blank=True)
    telefono = models.CharField(max_length=15)
    correo = models.EmailField()
    fecha_entrega = models.DateField()
    hora_entrega = models.TimeField()
    total = models.DecimalField(max_digits=10, decimal_places=2)
    creado = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Pedido {self.id} - {self.usuario.username}"


class PedidoItem(models.Model):
    pedido = models.ForeignKey(Pedido, on_delete=models.CASCADE, related_name="items")
    tipo = models.CharField(max_length=50)
    nombre = models.CharField(max_length=100)
    cantidad = models.IntegerField()
    tamaño = models.CharField(max_length=50, null=True, blank=True)
    sabor = models.CharField(max_length=50, null=True, blank=True)
    ingredientes_extra = models.TextField(null=True, blank=True)
    tematica = models.CharField(max_length=50, null=True, blank=True)
    descripcion_tematica = models.TextField(null=True, blank=True)
    imagen_tematica = models.ImageField(upload_to='tematicas/', null=True, blank=True)
    precio_unitario = models.DecimalField(max_digits=10, decimal_places=2)
    total = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return f"Item {self.nombre} - Pedido {self.pedido.id}"


class Buzon(models.Model):
    nombre = models.CharField(max_length=100)
    email = models.EmailField()
    ciudad = models.CharField(max_length=100)
    mensaje = models.TextField()

    def __str__(self):
        return f"{self.nombre} - {self.email}"