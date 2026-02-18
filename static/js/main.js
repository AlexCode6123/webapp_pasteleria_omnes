document.addEventListener("DOMContentLoaded", function () {
    const csrftoken = document.querySelector('meta[name="csrf-token"]').getAttribute("content");

    // Función para formatear números con formato CLP (pesos chilenos)
    function formatearNumero(numero) {
        return numero.toLocaleString('es-CL', { minimumFractionDigits: 0 });
    }

    // Actualizar contador del carrito
    function actualizarContadorCarrito() {
        fetch("/total_productos_carrito/")
            .then((response) => response.json())
            .then((data) => {
                if (data.success) {
                    const contador = document.querySelector(".badge.bg-danger");
                    if (contador) {
                        contador.textContent = data.total_productos;
                        contador.classList.add("shake");
                        setTimeout(() => contador.classList.remove("shake"), 500);
                    }
                }
            })
            .catch((error) => console.error("Error al obtener el total del carrito:", error));
    }

    // Función para modificar la cantidad en el carrito
    function modificarCantidad(productoId, accion) {
        fetch(`/actualizar_carrito/${productoId}/`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "X-CSRFToken": csrftoken,
            },
            body: JSON.stringify({ accion: accion }),
        })
            .then((response) => response.json())
            .then((data) => {
                if (data.success) {
                    // Actualizar la cantidad y el total por producto
                    const cantidadElemento = document.querySelector(`.cantidad-producto[data-id="${productoId}"]`);
                    const totalElemento = document.querySelector(`.total-item[data-id="${productoId}"]`);

                    if (cantidadElemento && totalElemento) {
                        cantidadElemento.textContent = data.nueva_cantidad;
                        totalElemento.textContent = `$${formatearNumero(data.total_producto)}`;
                    }

                    // Actualizar el total general del carrito
                    const totalCarritoElemento = document.getElementById("total-carrito");
                    if (totalCarritoElemento) {
                        totalCarritoElemento.textContent = `$${formatearNumero(data.total_carrito)}`;
                    }

                    // Actualizar el contador del carrito
                    actualizarContadorCarrito();
                } else {
                    console.error("Error al modificar la cantidad en el carrito:", data);
                }
            })
            .catch((error) => console.error("Error en la solicitud:", error));
    }

    // Asociar eventos a los botones de sumar y restar
    document.querySelectorAll(".btn-sumar").forEach((boton) => {
        boton.addEventListener("click", function () {
            const productoId = this.getAttribute("data-id");
            modificarCantidad(productoId, "sumar");
        });
    });

    document.querySelectorAll(".btn-restar").forEach((boton) => {
        boton.addEventListener("click", function () {
            const productoId = this.getAttribute("data-id");
            modificarCantidad(productoId, "restar");
        });
    });

    // Función para agregar un producto simple al carrito
    function agregarProductoAlCarrito(productoId) {
        fetch(`/agregar_producto/${productoId}/`, {
            method: "POST",
            headers: { "X-CSRFToken": csrftoken },
        })
            .then((response) => response.json())
            .then((data) => {
                if (data.success) {
                    Swal.fire({
                        title: "¡Producto agregado!",
                        text: "El producto se ha añadido al carrito.",
                        icon: "success",
                        timer: 2000,
                        showConfirmButton: true,
                    }).then(() => actualizarContadorCarrito());
                } else {
                    Swal.fire("Error", "No se pudo agregar el producto al carrito.", "error");
                }
            })
            .catch((error) => console.error("Error al agregar el producto al carrito:", error));
    }

    // Asociar eventos a los botones de agregar al carrito
    document.querySelectorAll(".agregar-al-carrito").forEach((boton) => {
        boton.addEventListener("click", function () {
            const productoId = this.getAttribute("data-id");
            agregarProductoAlCarrito(productoId);
        });
    });

    // Función para agregar torta personalizada al carrito
    function agregarTortaAlCarrito() {
        const tamañoId = document.getElementById("tamaño-select").value;
        const saborId = document.getElementById("selector-sabor").value;
        const ingredientesSeleccionados = Array.from(
            document.querySelectorAll(".ingrediente-extra-btn.btn-success")
        ).map((btn) => btn.getAttribute("data-id"));

        const agregarTematica = document.getElementById("tematica-check").checked;
        const descripcionTematica = agregarTematica
            ? document.getElementById("descripcion-tematica").value
            : null;
        const imagenTematica = agregarTematica
            ? document.getElementById("imagen-tematica").files[0]
            : null;

        const formData = new FormData();
        formData.append("tamaño_id", tamañoId);
        formData.append("sabor_id", saborId);
        formData.append("ingredientes_extra", JSON.stringify(ingredientesSeleccionados));
        formData.append("tematica", agregarTematica);
        if (agregarTematica) {
            formData.append("descripcion_tematica", descripcionTematica);
            formData.append("imagen_tematica", imagenTematica);
        }

        fetch("/agregar_torta/", {
            method: "POST",
            headers: { "X-CSRFToken": csrftoken },
            body: formData,
        })
            .then((response) => response.json())
            .then((data) => {
                if (data.success) {
                    Swal.fire({
                        title: "¡Torta agregada!",
                        text: "La torta personalizada se ha añadido al carrito.",
                        icon: "success",
                        timer: 2000,
                        showConfirmButton: true,
                    }).then(() => actualizarContadorCarrito());
                } else {
                    Swal.fire("Error", "No se pudo agregar la torta al carrito.", "error");
                }
            })
            .catch((error) => console.error("Error al agregar la torta personalizada:", error));
    }

    const botonAgregarTorta = document.getElementById("btn-agregar-carrito");
    if (botonAgregarTorta) {
        botonAgregarTorta.addEventListener("click", agregarTortaAlCarrito);
    }

    // Función para guardar datos de entrega con SweetAlert
    function guardarEntrega(metodoEntrega, fechaSeleccionada, horaSeleccionada) {
        fetch("/guardar_entrega/", {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "X-CSRFToken": csrftoken,
            },
            body: JSON.stringify({
                metodo_entrega: metodoEntrega,
                fecha_entrega: fechaSeleccionada,
                hora_entrega: horaSeleccionada,
            }),
        })
            .then((response) => response.json())
            .then((data) => {
                if (data.success) {
                    Swal.fire("¡Éxito!", data.message, "success");
                } else {
                    Swal.fire("Error", data.error || "Ocurrió un problema.", "error");
                }
            })
            .catch((error) => Swal.fire("Error", "No se pudo conectar con el servidor.", "error"));
    }

    // Manejar envío del formulario de entrega
    const entregaForm = document.getElementById("entrega-form");
    if (entregaForm) {
        entregaForm.addEventListener("submit", function (event) {
            event.preventDefault();

            const metodoEntrega = document.querySelector('input[name="metodo-entrega"]:checked').value;
            const fechaSeleccionada = document.getElementById("fecha-entrega").value;
            const horaSeleccionada = document.getElementById("hora-entrega").value;

            if (!fechaSeleccionada || !horaSeleccionada) {
                Swal.fire({
                    title: "Error",
                    text: "Por favor, selecciona una fecha y una hora válidas.",
                    icon: "error",
                });
                return;
            }

            guardarEntrega(metodoEntrega, fechaSeleccionada, horaSeleccionada);
        });
    }

    // Inicializar contador del carrito
    actualizarContadorCarrito();
});
