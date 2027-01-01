# Revisión visual del dashboard

Esta guía sirve para probar la selección ampliada de algoritmos y el nuevo
dashboard bilingüe en un navegador real. La revisión anterior, de 12 grupos,
fue confirmada para la versión previa y no sustituye esta nueva comprobación.

## 1. Preparar el repositorio

Después de integrar el PR que contiene estos cambios, desde la raíz del
repositorio:

```sh
git switch main
git pull --ff-only
docker build -t pqc-framework:local .
mkdir -p results
```

La construcción necesita acceso a Internet. Los pasos posteriores se ejecutan
sin red.

## 2. Generar los datos para la revisión

Ejecuta la configuración predeterminada:

```sh
docker run --rm --network none --user "$(id -u):$(id -g)" \
  -v "$PWD:/work" -w /work pqc-framework:local \
  python3 -m pqc_framework run --output results
```

Con la versión actual de la biblioteca se seleccionan **34 variantes**: 19 KEM
y 15 de firma. Se realizan **5 calentamientos y 100 mediciones por operación**.
Una ejecución completa y correcta produce **102 grupos y 10.200
observaciones**, sin contar los calentamientos. Puede tardar considerablemente,
en especial por algunas variantes de Classic McEliece.

La salida JSON muestra el `run_id`, el directorio y el estado. Comprueba que el
estado sea `completed` y sustituye `RUN_ID` por el identificador mostrado en
los comandos siguientes. No publiques los resultados sin revisar sus
metadatos y posibles datos sensibles.

### Alternativa rápida para revisar solo la interfaz

Para una comprobación inicial más corta, puedes ejecutar:

```sh
docker run --rm --network none --user "$(id -u):$(id -g)" \
  -v "$PWD:/work" -w /work pqc-framework:local \
  python3 -m pqc_framework run \
  --algorithm ML-KEM-768 --algorithm BIKE-L1 \
  --algorithm ML-DSA-65 --algorithm SLH_DSA_PURE_SHA2_128F \
  --repetitions 2 --warmup 1 --output results
```

Esta alternativa produce 12 grupos si termina correctamente. Permite probar la
interfaz, pero **no valida todas las variantes** y no tendrá intervalos de
confianza, porque cada grupo contiene menos de 30 observaciones correctas.

## 3. Generar el dashboard y el informe

Usa el `RUN_ID` de la ejecución que quieras revisar:

```sh
docker run --rm --network none --user "$(id -u):$(id -g)" \
  -v "$PWD:/work" -w /work pqc-framework:local \
  python3 -m pqc_framework dashboard results/RUN_ID \
  --output results/dashboard-RUN_ID.html
```

```sh
docker run --rm --network none --user "$(id -u):$(id -g)" \
  -v "$PWD:/work" -w /work pqc-framework:local \
  python3 -m pqc_framework report results/RUN_ID \
  --output results/report-RUN_ID
```

Abre `results/dashboard-RUN_ID.html` en Firefox o Chrome con JavaScript
habilitado. Para contrastar los valores, consulta
`results/report-RUN_ID/index.html` o `results/report-RUN_ID/summary.json`.
Los comandos no sobrescriben archivos o directorios de salida existentes;
elige otro nombre si ya existen.

## 4. Lista de comprobación

### Categorías y filtros

- [ ] El dashboard muestra el identificador y el estado de la ejecución.
- [ ] KEM y firmas aparecen en **categorías separadas**: ninguna vista mezcla
      algoritmos de ambas categorías.
- [ ] En la ejecución completa, la categoría KEM muestra **19 algoritmos y 57
      grupos**, y la de firmas **15 algoritmos y 45 grupos**. Para la alternativa
      rápida se esperan dos algoritmos y seis grupos por categoría.
- [ ] Los filtros de algoritmo y operación funcionan por separado y combinados.
- [ ] Al cambiar de categoría, los filtros anteriores se restablecen y solo
      aparecen las opciones correspondientes a la nueva categoría.

### Idioma y comprensión

- [ ] El selector cambia los textos explicativos entre **inglés y español**.
- [ ] El idioma se puede cambiar sin perder la categoría y los filtros activos.
- [ ] La guía explica operaciones, mediana, cuartiles, RIC, intervalo de
      confianza y observaciones fallidas o faltantes.
- [ ] Se aclara que el rendimiento no mide la seguridad y que los parámetros
      de algoritmos distintos no son automáticamente equivalentes.
- [ ] Se indica que cada gráfico usa su propia escala; sus longitudes no deben
      compararse directamente.

### Presentación y cifras

- [ ] Las tarjetas, filtros, tabla, gráficos y guía se leen en una ventana ancha
      y en una estrecha; la tabla se puede desplazar horizontalmente si hace
      falta.
- [ ] Las cifras coinciden con el informe de la misma ejecución. El dashboard
      muestra **microsegundos (µs)** y el informe/JSON usa **nanosegundos (ns)**:
      divide los nanosegundos entre 1.000 y ten en cuenta el redondeo visual.
- [ ] En una ejecución completa aparecen intervalos de confianza para los
      grupos con al menos 30 observaciones correctas; en la prueba rápida se
      muestran como no disponibles.
- [ ] La consola del navegador —F12 → **Consola**— no muestra errores de
      JavaScript.

Si encuentras algún problema, guarda una captura, anota el navegador y copia el
texto de la consola para facilitar su diagnóstico.
