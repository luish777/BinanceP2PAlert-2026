import flet as ft
import requests
import asyncio
from datetime import datetime
from typing import List, Dict


# ====================== CONFIGURACIÓN POR DEFECTO ======================
DEFAULT_MAX_BUY = 28.00
DEFAULT_MIN_SELL = 28.20
DEFAULT_MIN_USDT = 50
DEFAULT_INTERVAL = 45  # segundos

URL = "https://p2p.binance.com/bapi/c2c/v2/friendly/c2c/adv/search"
HEADERS = {
    "Content-Type": "application/json",
    "clienttype": "web",
    "lang": "es",
    "User-Agent": "Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36"
}


class BinanceP2PAlert:
    def __init__(self, page: ft.Page):
        self.page = page
        self.monitoring = False
        self.last_buy_price = None
        self.last_sell_price = None

        # Configuración
        self.max_buy = DEFAULT_MAX_BUY
        self.min_sell = DEFAULT_MIN_SELL
        self.min_usdt = DEFAULT_MIN_USDT
        self.interval = DEFAULT_INTERVAL

        # Controles UI
        self.status_text = ft.Text("Detenido", size=14, color=ft.Colors.RED_400)
        self.last_check_text = ft.Text("Última revisión: —", size=12, color=ft.Colors.GREY_500)
        self.buy_list = ft.Column(spacing=8, scroll=ft.ScrollMode.AUTO)
        self.sell_list = ft.Column(spacing=8, scroll=ft.ScrollMode.AUTO)

        # Campos de configuración
        self.max_buy_field = ft.TextField(
            label="Precio máximo compra (L)", value=str(DEFAULT_MAX_BUY), width=180
        )
        self.min_sell_field = ft.TextField(
            label="Precio mínimo venta (L)", value=str(DEFAULT_MIN_SELL), width=180
        )
        self.min_usdt_field = ft.TextField(
            label="Mínimo USDT disponible", value=str(DEFAULT_MIN_USDT), width=180
        )
        self.interval_field = ft.TextField(
            label="Intervalo (segundos)", value=str(DEFAULT_INTERVAL), width=180
        )

        self.start_btn = ft.ElevatedButton(
            "▶ Iniciar monitoreo",
            bgcolor=ft.Colors.GREEN_700,
            color=ft.Colors.WHITE,
            on_click=self.toggle_monitoring,
            width=220,
            height=48,
        )

    def search_ads(self, trade_type: str) -> List[Dict]:
        payload = {
            "asset": "USDT",
            "fiat": "HNL",
            "tradeType": trade_type,
            "page": 1,
            "rows": 10,
            "payTypes": [],
            "publisherType": None,
        }
        try:
            r = requests.post(URL, headers=HEADERS, json=payload, timeout=12)
            data = r.json()
            if data.get("code") == "000000":
                return data.get("data", [])
        except Exception as e:
            print(f"Error API: {e}")
        return []

    def process_ads(self, ads: List, is_buy: bool) -> List[Dict]:
        results = []
        for item in ads:
            adv = item.get("adv", {})
            advertiser = item.get("advertiser", {})
            try:
                price = float(adv.get("price", 9999))
                available = float(
                    adv.get("surplusAmount") or adv.get("tradableQuantity") or 0
                )
                min_limit = float(adv.get("minSingleTransAmount", 0))
                max_limit = float(adv.get("maxSingleTransAmount", 0))
            except Exception:
                continue

            if available < self.min_usdt:
                continue

            if is_buy and price > self.max_buy:
                continue
            if not is_buy and price < self.min_sell:
                continue

            banks = [
                m.get("tradeMethodName", "") for m in adv.get("tradeMethods", [])
            ]

            results.append(
                {
                    "price": price,
                    "available": available,
                    "min_limit": min_limit,
                    "max_limit": max_limit,
                    "nickname": advertiser.get("nickName", "Desconocido"),
                    "banks": banks[:3],
                    "adv_no": adv.get("advNo"),
                }
            )

        results.sort(key=lambda x: x["price"], reverse=not is_buy)
        return results[:5]

    def create_ad_card(self, ad: Dict, is_buy: bool) -> ft.Container:
        color = ft.Colors.GREEN_700 if is_buy else ft.Colors.BLUE_700
        banks_str = ", ".join(ad["banks"]) if ad["banks"] else "Varios bancos"

        return ft.Container(
            content=ft.Column(
                [
                    ft.Row(
                        [
                            ft.Text(
                                f"L {ad['price']:.2f}",
                                size=20,
                                weight=ft.FontWeight.BOLD,
                                color=color,
                            ),
                            ft.Text(ad["nickname"], size=14, color=ft.Colors.GREY_700),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    ft.Text(f"💰 {ad['available']:.2f} USDT", size=13),
                    ft.Text(
                        f"📋 L {ad['min_limit']:,.0f} – L {ad['max_limit']:,.0f}", size=13
                    ),
                    ft.Text(f"🏦 {banks_str}", size=12, color=ft.Colors.GREY_600),
                ],
                spacing=4,
            ),
            padding=12,
            border_radius=10,
            bgcolor=ft.Colors.GREY_100,
            border=ft.border.all(1, ft.Colors.GREY_300),
        )

    def update_lists(self, buy_ads: List, sell_ads: List):
        self.buy_list.controls.clear()
        self.sell_list.controls.clear()

        if buy_ads:
            for ad in buy_ads:
                self.buy_list.controls.append(self.create_ad_card(ad, True))
        else:
            self.buy_list.controls.append(
                ft.Text("No hay oportunidades de compra", color=ft.Colors.GREY_500)
            )

        if sell_ads:
            for ad in sell_ads:
                self.sell_list.controls.append(self.create_ad_card(ad, False))
        else:
            self.sell_list.controls.append(
                ft.Text("No hay oportunidades de venta", color=ft.Colors.GREY_500)
            )

        self.last_check_text.value = (
            f"Última revisión: {datetime.now().strftime('%H:%M:%S')}"
        )
        self.page.update()

    def show_notification(self, title: str, body: str):
        self.page.snack_bar = ft.SnackBar(
            content=ft.Text(f"{title}\n{body}"),
            bgcolor=ft.Colors.GREEN_800 if "COMPRA" in title else ft.Colors.BLUE_800,
            duration=6000,
        )
        self.page.snack_bar.open = True
        self.page.update()

    async def monitoring_loop(self):
        while self.monitoring:
            try:
                # Compra (tradeType=BUY → vendedores)
                buy_raw = self.search_ads("BUY")
                good_buys = self.process_ads(buy_raw, is_buy=True)

                # Venta (tradeType=SELL → compradores)
                sell_raw = self.search_ads("SELL")
                good_sells = self.process_ads(sell_raw, is_buy=False)

                self.update_lists(good_buys, good_sells)

                # Alertas solo si hay cambio relevante
                if good_buys:
                    best = good_buys[0]["price"]
                    if self.last_buy_price is None or best < self.last_buy_price:
                        self.show_notification(
                            "🟢 OPORTUNIDAD DE COMPRA",
                            f"USDT a L {best:.2f} — {good_buys[0]['nickname']}",
                        )
                        self.last_buy_price = best
                else:
                    self.last_buy_price = None

                if good_sells:
                    best = good_sells[0]["price"]
                    if self.last_sell_price is None or best > self.last_sell_price:
                        self.show_notification(
                            "🔵 OPORTUNIDAD DE VENTA",
                            f"USDT a L {best:.2f} — {good_sells[0]['nickname']}",
                        )
                        self.last_sell_price = best
                else:
                    self.last_sell_price = None

            except Exception as e:
                print(f"Error en loop: {e}")

            await asyncio.sleep(self.interval)

    def toggle_monitoring(self, e):
        if not self.monitoring:
            # Guardar configuración
            try:
                self.max_buy = float(self.max_buy_field.value)
                self.min_sell = float(self.min_sell_field.value)
                self.min_usdt = float(self.min_usdt_field.value)
                self.interval = max(20, int(self.interval_field.value))
            except Exception:
                self.page.snack_bar = ft.SnackBar(
                    content=ft.Text("Revisa los valores de configuración"),
                    bgcolor=ft.Colors.RED,
                )
                self.page.snack_bar.open = True
                self.page.update()
                return

            self.monitoring = True
            self.status_text.value = "Monitoreando..."
            self.status_text.color = ft.Colors.GREEN_600
            self.start_btn.text = "⏹ Detener"
            self.start_btn.bgcolor = ft.Colors.RED_700
            self.page.run_task(self.monitoring_loop)
        else:
            self.monitoring = False
            self.status_text.value = "Detenido"
            self.status_text.color = ft.Colors.RED_400
            self.start_btn.text = "▶ Iniciar monitoreo"
            self.start_btn.bgcolor = ft.Colors.GREEN_700

        self.page.update()

    def build(self):
        header = ft.Container(
            content=ft.Column(
                [
                    ft.Text("Binance P2P Alert", size=24, weight=ft.FontWeight.BOLD),
                    ft.Text("USDT / HNL — Honduras", size=13, color=ft.Colors.GREY_600),
                    ft.Row([self.status_text, self.last_check_text], spacing=20),
                    self.start_btn,
                ],
                spacing=6,
            ),
            padding=16,
        )

        config_section = ft.Container(
            content=ft.Column(
                [
                    ft.Text("⚙️ Configuración", size=16, weight=ft.FontWeight.BOLD),
                    ft.Row([self.max_buy_field, self.min_sell_field], wrap=True),
                    ft.Row([self.min_usdt_field, self.interval_field], wrap=True),
                ],
                spacing=10,
            ),
            padding=16,
        )

        buy_section = ft.Container(
            content=ft.Column(
                [
                    ft.Text(
                        "🟢 Mejores precios para COMPRAR",
                        size=16,
                        weight=ft.FontWeight.BOLD,
                        color=ft.Colors.GREEN_700,
                    ),
                    self.buy_list,
                ]
            ),
            padding=16,
            expand=True,
        )

        sell_section = ft.Container(
            content=ft.Column(
                [
                    ft.Text(
                        "🔵 Mejores precios para VENDER",
                        size=16,
                        weight=ft.FontWeight.BOLD,
                        color=ft.Colors.BLUE_700,
                    ),
                    self.sell_list,
                ]
            ),
            padding=16,
            expand=True,
        )

        return ft.Column(
            [
                header,
                ft.Divider(),
                config_section,
                ft.Divider(),
                buy_section,
                ft.Divider(),
                sell_section,
            ],
            scroll=ft.ScrollMode.AUTO,
            expand=True,
        )


def main(page: ft.Page):
    page.title = "Binance P2P Alert"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.padding = 0
    page.window.width = 400
    page.window.height = 800

    app = BinanceP2PAlert(page)
    page.add(app.build())


if __name__ == "__main__":
    ft.app(target=main)
