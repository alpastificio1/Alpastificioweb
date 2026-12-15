/* ======================================
   FOTOS LIVIANAS (WEBP) CON RESPALDO

   Las fotos se piden en formato .webp, que
   pesa casi la mitad. Si una foto .webp no
   existe, se prueba automáticamente la misma
   foto en .jpeg (o la indicada en
   data-respaldo). Así, si subes una foto
   nueva como .jpeg, también se mostrará.

   Si tampoco existe, no se muestra (ni icono
   roto ni otra foto en su lugar): la imagen
   recibe la clase "sin-foto" y la tarjeta se
   ve solo con texto.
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

    /* Devuelve la versión de respaldo de una foto,
       o null si ya no hay otra que probar */
    function respaldo(imagen) {
        var actual = imagen.getAttribute('src') || '';
        var indicado = imagen.getAttribute('data-respaldo');

        if (indicado && actual !== indicado) {
            return indicado;
        }

        if (/\.webp$/i.test(actual)) {
            return actual.replace(/\.webp$/i, '.jpeg');
        }

        return null;
    }

    function fallo(imagen) {
        var otra = respaldo(imagen);

        if (otra) {
            imagen.setAttribute('src', otra);
        } else {
            ocultar(imagen);
        }
    }

    imagenes.forEach(function (imagen) {
        imagen.addEventListener('error', function () {
            fallo(imagen);
        });

        /* Al cambiar de opción (bebidas, panini...) la
           nueva foto puede existir aunque la anterior no */
        imagen.addEventListener('load', function () {
            mostrar(imagen);
        });

        /* La imagen pudo fallar antes de que cargara este script */
        if (imagen.complete && imagen.naturalWidth === 0 && imagen.getAttribute('src')) {
            fallo(imagen);
        }
    });

    /* Cuando terminan de cargar las letras (Lora,
       Cormorant) el texto cambia de tamaño: se
       recalcula la altura de las tarjetas */
    if (document.fonts && document.fonts.ready) {
        document.fonts.ready.then(recalcularAlturas);
    }
})();
