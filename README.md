# PQC Framework

Entorno inicial para experimentos reproducibles de rendimiento con criptografía
poscuántica. Es un laboratorio experimental, no una configuración de producción.

## Uso

Requiere Docker con BuildKit y acceso a Internet para descargar dependencias.

```sh
docker build -t pqc-framework:local .
docker run --rm -it -v "$PWD:/work" -w /work pqc-framework:local
```

Dentro del contenedor: `openssl version`, `openssl list -providers` y
`python3 --version`. Para instalar dependencias Python adicionales usa un
entorno virtual en el directorio de trabajo.

## Alcance y reproducibilidad

Receta adaptada de `pqc-gateway/docker/Dockerfile.gateway`, no una exportación
del contenedor local `pqc`: este usaba Ubuntu 26.04 y podía contener cambios
manuales. La receta usa Ubuntu 24.04 por digest, OpenSSL 3.5.10 con SHA-256,
liboqs 0.16.0 y oqs-provider 0.12.0 por commit. Incluye la adaptación local
para X25519-BIKE-L1 del gateway, y Python del repositorio de Ubuntu.

Los paquetes APT no están fijados; la reconstrucción no garantiza imágenes
idénticas. Arquitectura, CPU, sistema anfitrión y carga influyen en los
resultados: registrar sus datos y las versiones al medir. La disponibilidad
de un algoritmo no demuestra su uso o negociación.

La imagen no contiene claves del contenedor original. No guardes claves,
credenciales ni resultados sensibles en Git. `liboqs` y `oqs-provider` son
experimentales; no usar este laboratorio para tráfico o secretos reales.
