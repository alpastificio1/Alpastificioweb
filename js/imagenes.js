/* ======================================
   FOTOS QUE TODAVÍA NO EXISTEN

   Si una foto no se encuentra en la carpeta
   media, no se muestra (ni icono roto ni otra
   foto en su lugar): la imagen recibe la clase
   "sin-foto" y la tarjeta se ve solo con texto.

   Cuando subas la foto con el nombre que aparece
   en el src, se mostrará automáticamente.
   ====================================== */

(function () {
    var imagenes = document.querySelectorAll('img');

    /* Las tarjetas que giran calculan su altura con
       el evento resize: se avisa cuando cambia una foto */
    var avisoPendiente = false;

    function recalcularAlturas() {
        if (avisoPendiente) {
            return;
        }

        avisoPendiente = true;

        requestAnimationFrame(function () {
            avisoPendiente = false;
            window.dispatchEvent(new Event('resize'));
        });
    }

    function ocultar(imagen) {
        if (!imagen.classList.contains('sin-foto')) {
            imagen.classList.add('sin-foto');
            recalcularAlturas();
        }
    }

    function mostrar(imagen) {
        if (imagen.classList.contains('sin-foto')) {
            imagen.classList.remove('sin-foto');
            recalcularAlturas();
        }
    }

    imagenes.forEach(function (imagen) {
        imagen.addEventListener('error', function () {
            ocultar(imagen);
        });

        /* Al cambiar de opción (bebidas, panini...) la
           nueva foto puede existir aunque la anterior no */
        imagen.addEventListener('load', function () {
            mostrar(imagen);
        });

        /* La imagen pudo fallar antes de que cargara este script */
        if (imagen.complete && imagen.naturalWidth === 0 && imagen.getAttribute('src')) {
            ocultar(imagen);
        }
    });

    /* Cuando terminan de cargar las letras (Lora,
       Cormorant) el texto cambia de tamaño: se
       recalcula la altura de las tarjetas */
    if (document.fonts && document.fonts.ready) {
        document.fonts.ready.then(recalcularAlturas);
    }
})();
