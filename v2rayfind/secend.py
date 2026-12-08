#!/usr/bin/env python3
"""
Script to find healthy VLESS configs using the stable V2RayServerFinder API.
This approach avoids internal Pipeline source structure issues.
"""

from v2ray_finder import V2RayServerFinder, RateLimitError

def main():
    # --- Settings ---
    MAX_LATENCY_MS = 800.0
    MIN_QUALITY_SCORE = 60.0
    HEALTH_TIMEOUT = 5.0
    OUTPUT_FILE = "working_vless.txt"

    print("Searching and health-checking servers... (this may take a few minutes)")

    try:
        # Create Finder instance (reads GITHUB_TOKEN from environment)
        finder = V2RayServerFinder.from_env()

        # Fetch servers with health check enabled.
        # This method is the documented, stable way to get healthy servers.
        servers = finder.get_servers_with_health(
            check_health=True,
            health_timeout=HEALTH_TIMEOUT,
            min_quality_score=MIN_QUALITY_SCORE,
            filter_unhealthy=True,
        )

        if not servers:
            print("WARNING: No healthy servers found matching the criteria.")
            return

        # Filter only VLESS protocol
        vless_servers = [s for s in servers if s.get("protocol") == "vless"]

        if not vless_servers:
            print("WARNING: No VLESS configs found among healthy servers.")
            return

        # Final filter based on acceptable latency
        final_servers = []
        for s in vless_servers:
            latency = s.get("latency_ms")
            if latency is not None and latency <= MAX_LATENCY_MS:
                final_servers.append(s)

        if not final_servers:
            print(f"WARNING: No VLESS configs with latency below {MAX_LATENCY_MS}ms found.")
            return

        # Sort by latency (lowest first)
        final_servers.sort(key=lambda x: x.get("latency_ms", float('inf')))

        # Save to file
        with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
            for s in final_servers:
                config = s.get("config", "")
                if config.startswith("vless://"):
                    f.write(config + "\n")

        # Show summary
        print("\n" + "=" * 60)
        print(f"OK: {len(final_servers)} healthy VLESS configs found and saved to '{OUTPUT_FILE}'.")
        print("\nTop 10 servers (by latency):")
        print(f"{'Protocol':<8} | {'Quality':<8} | {'Latency (ms)':<12} | {'Address (partial)'}")
        print("-" * 60)
        for s in final_servers[:10]:
            config_snippet = s.get("config", "")[:40] + "..."
            print(
                f"{s.get('protocol', 'N/A'):<8} | "
                f"{s.get('quality_score', 0):<8.1f} | "
                f"{s.get('latency_ms', 0):<12.1f} | "
                f"{config_snippet}"
            )

    except RateLimitError as e:
        print(f"ERROR: GitHub rate limit exceeded: {e}")
        print("   Please set a valid GITHUB_TOKEN.")
    except Exception as e:
        err_msg = str(e)
        if "rate limit" in err_msg.lower():
            print(f"ERROR: GitHub rate limit exceeded: {err_msg}")
            print("   Please set a valid GITHUB_TOKEN.")
        elif "network" in err_msg.lower() or "connection" in err_msg.lower() or "timeout" in err_msg.lower():
            print(f"ERROR: Network error: {err_msg}")
            print("   Check your internet connection and try again.")
        else:
            print(f"ERROR: Unexpected error: {err_msg}")

if __name__ == "__main__":
    main()