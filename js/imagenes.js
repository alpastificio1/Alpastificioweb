/* ======================================
   IMÁGENES DE RESPALDO

   Si una foto todavía no existe en media,
   se muestra en su lugar:
   1. la imagen indicada en data-respaldo, o
   2. la imagen de la categoría (category-image).

   Cuando subas la foto con el nombre que aparece
   en el src, se mostrará automáticamente.
   ====================================== */

(function () {
    var hero = document.querySelector('.category-image');
    var imagenes = document.querySelectorAll('img');

    function respaldoDe(imagen) {
        var propio = imagen.getAttribute('data-respaldo');

        if (propio) {
            return new URL(propio, document.baseURI).href;
        }

        return hero && imagen !== hero ? hero.src : '';
    }

    function estaRota(imagen) {
        return imagen.complete && imagen.naturalWidth === 0 && imagen.getAttribute('src');
    }

    function aplicarRespaldo(imagen) {
        var respaldo = respaldoDe(imagen);

        /* Evita un ciclo si el respaldo tampoco carga */
        if (!respaldo || imagen.src === respaldo) {
            return;
        }

        imagen.src = respaldo;
    }

    /* Si la portada cambió a su respaldo, las fotos que
       apuntaban a la portada rota se vuelven a intentar */
    function reintentar() {
        imagenes.forEach(function (imagen) {
            if (imagen !== hero && estaRota(imagen)) {
                aplicarRespaldo(imagen);
            }
        });
    }

    imagenes.forEach(function (imagen) {
        imagen.addEventListener('error', function () {
            aplicarRespaldo(imagen);

            if (imagen === hero) {
                reintentar();
            }
        });

        /* La imagen pudo fallar antes de que cargara este script */
        if (estaRota(imagen)) {
            aplicarRespaldo(imagen);
        }
    });

    if (hero && estaRota(hero)) {
        reintentar();
    }
})();
