# Binance P2P Alert

App para detectar oportunidades de **comprar USDT barato** y **vender USDT caro** en Binance P2P (Honduras - HNL).

## Características

- Monitoreo de precios de compra y venta de USDT/HNL
- Configuración de precio máximo de compra y mínimo de venta
- Filtro por cantidad mínima de USDT
- Intervalo de revisión configurable
- Notificaciones en pantalla cuando aparece una buena oportunidad
- Solo lectura: no opera ni pide credenciales de Binance

## Cómo generar la APK con GitHub Actions

1. Crea un repositorio nuevo en GitHub.
2. Sube todos los archivos de este proyecto.
3. Ve a la pestaña **Actions**.
4. Selecciona el workflow **Build APK**.
5. Haz clic en **Run workflow** → **Run workflow**.
6. Espera entre 8 y 20 minutos (la primera vez tarda más).
7. Cuando termine en verde, entra al run → sección **Artifacts**.
8. Descarga `binance-p2p-alert-apk`.
9. Dentro del zip está el `.apk`. Instálalo en tu teléfono (permite "apps desconocidas").

## Probar en escritorio (opcional)

```bash
pip install flet requests
flet run
```

## Notas

- La app funciona mejor dejándola abierta o en segundo plano reciente.
- Android limita el monitoreo en segundo plano profundo.
- Para alertas 24/7 más confiables puedes combinarla con el bot de Telegram / Colab.
