#!/usr/bin/env python3
"""
اسکریپت پیدا کردن کانفیگ‌های VLESS سالم با استفاده از کتابخانه v2ray-finder.
"""

import os
from v2ray_finder import V2RayServerFinder, RateLimitError, NetworkError

def main():
    # --- تنظیمات ---
    # حداکثر تأخیر قابل قبول (میلی‌ثانیه)
    MAX_LATENCY_MS = 800.0
    # حداقل امتیاز کیفیت (از 0 تا 100)
    MIN_QUALITY_SCORE = 60.0
    # تایم‌اوت برای هر تست سلامت (ثانیه)
    HEALTH_TIMEOUT = 5.0
    # نام فایل خروجی
    OUTPUT_FILE = "working_vless.txt"

    print("🔍 در حال جستجو و بررسی سلامت سرورها... (ممکن است چند دقیقه طول بکشد)")

    try:
        # ایجاد نمونه از Finder (توکن را به‌طور خودکار از محیط می‌خواند)
        finder = V2RayServerFinder.from_env()

        # دریافت سرورها همراه با بررسی سلامت
        # این متد خودش کار تست TCP و اندازه‌گیری تأخیر را انجام می‌دهد[reference:1]
        servers = finder.get_servers_with_health(
            check_health=True,
            health_timeout=HEALTH_TIMEOUT,
            min_quality_score=MIN_QUALITY_SCORE,
            filter_unhealthy=True,
        )

        if not servers:
            print("⚠️ هیچ سرور سالمی با معیارهای تعیین‌شده پیدا نشد.")
            return

        # فیلتر کردن فقط پروتکل VLESS
        vless_servers = [s for s in servers if s.get("protocol") == "vless"]

        if not vless_servers:
            print("⚠️ در میان سرورهای سالم، هیچ کانفیگ VLESS یافت نشد.")
            return

        # فیلتر نهایی بر اساس تأخیر مجاز
        final_servers = []
        for s in vless_servers:
            latency = s.get("latency_ms")
            if latency is not None and latency <= MAX_LATENCY_MS:
                final_servers.append(s)

        if not final_servers:
            print(f"⚠️ هیچ کانفیگ VLESS با تأخیر کمتر از {MAX_LATENCY_MS}ms پیدا نشد.")
            return

        # مرتب‌سازی بر اساس تأخیر (از کم به زیاد)
        final_servers.sort(key=lambda x: x.get("latency_ms", float('inf')))

        # ذخیره در فایل
        with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
            for s in final_servers:
                config = s.get("config", "")
                if config.startswith("vless://"):
                    f.write(config + "\n")

        # نمایش خلاصه نتایج
        print("\n" + "=" * 60)
        print(f"✅ {len(final_servers)} کانفیگ VLESS سالم پیدا شد و در فایل '{OUTPUT_FILE}' ذخیره گردید.")
        print("\n📊 ۱۰ سرور برتر (بر اساس تأخیر):")
        print(f"{'پروتکل':<8} | {'کیفیت':<8} | {'تأخیر (ms)':<12} | {'آدرس (بخشی)'}")
        print("-" * 60)
        for s in final_servers[:10]:
            config_snippet = s.get("config", "")[:40] + "..."
            print(f"{s.get('protocol', 'N/A'):<8} | {s.get('quality_score', 0):<8.1f} | {s.get('latency_ms', 0):<12.1f} | {config_snippet}")

    except RateLimitError as e:
        print(f"❌ خطای محدودیت نرخ GitHub: {e}")
        print("   لطفاً یک GITHUB_TOKEN معتبر تنظیم کنید.")
    except NetworkError as e:
        print(f"❌ خطای شبکه: {e}")
    except Exception as e:
        print(f"❌ خطای پیش‌بینی‌نشده: {e}")

if __name__ == "__main__":
    main()
