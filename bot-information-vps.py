import os
import time
import socket
import platform
import logging
import asyncio

import psutil

from datetime import timedelta
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes
)

# =====================================
# CONFIGURATION
# =====================================

TOKEN = os.getenv("8910580874:AAFbVSg3B8V0q7KLKlwbzglxmkGjOUzoG0U")
ADMIN_ID = int(os.getenv("ADMIN_ID", "6986817261"))

if not TOKEN or not ADMIN_ID:
    raise RuntimeError("Bot configuration missing!")

# =====================================
# LOGGING
# =====================================

logging.basicConfig(
    format="%(asctime)s - %(levelname)s - %(message)s",
    level=logging.INFO
)

logger = logging.getLogger("AWS_MONITOR")

# =====================================
# SECURITY
# =====================================

def authorized(update: Update):

    user = update.effective_user
    chat = update.effective_chat

    if not user or not chat:
        return False

    if user.id != ADMIN_ID:
        logger.warning(
            "Unauthorized access attempt"
        )
        return False

    if chat.type != "private":
        return False

    return True


async def security_check(update, context):

    if not authorized(update):
        if update.effective_message:
            await update.effective_message.reply_text(
                "⛔ Access Denied"
            )
        return False

    return True


# =====================================
# SYSTEM INFORMATION
# =====================================

def get_cpu_name():

    try:
        with open("/proc/cpuinfo") as f:

            for line in f:

                if "model name" in line:
                    return line.split(":", 1)[1].strip()

    except Exception:
        pass

    return platform.processor() or "Unknown"


def get_uptime():

    seconds = int(time.time() - psutil.boot_time())

    return str(timedelta(seconds=seconds))


def bar(value):

    value = max(0, min(100, value))

    filled = round(value / 10)

    return "🟩" * filled + "⬜" * (10 - filled)


def gb(value):

    return f"{value / (1024 ** 3):.2f} GB"


# =====================================
# START
# =====================================

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):

    if not await security_check(update, context):
        return

    await update.message.reply_text(
        """
🚀 AWS SERVER MONITOR

🟢 Server Connected Successfully!

Welcome to your server dashboard.

Use /status to view server information.

Use /help to see all commands.
"""
    )


# =====================================
# FULL STATUS
# =====================================

async def status(update: Update, context: ContextTypes.DEFAULT_TYPE):

    if not await security_check(update, context):
        return

    cpu = psutil.cpu_percent(interval=1)

    ram = psutil.virtual_memory()

    disk = psutil.disk_usage("/")

    text = f"""
╔══════════════════════╗
    🖥 AWS SERVER MONITOR
╚══════════════════════╝

🟢 SERVER STATUS: ONLINE

📍 SERVER INFORMATION
━━━━━━━━━━━━━━━━━━

🖥 Host: {socket.gethostname()}

🐧 OS: {platform.system()} {platform.release()}

⚙️ CPU:
{get_cpu_name()}

🔢 Cores: {psutil.cpu_count()}

⏱ Uptime:
{get_uptime()}

⚡ CPU USAGE
━━━━━━━━━━━━━━━━━━

{bar(cpu)}

Usage: {cpu}%

🧠 MEMORY
━━━━━━━━━━━━━━━━━━

Total: {gb(ram.total)}

Used: {gb(ram.used)}

Available: {gb(ram.available)}

Usage: {ram.percent}%

💾 STORAGE
━━━━━━━━━━━━━━━━━━

Total: {gb(disk.total)}

Used: {gb(disk.used)}

Free: {gb(disk.free)}

Usage: {disk.percent}%

━━━━━━━━━━━━━━━━━━

🟢 MONITORING ACTIVE
"""

    await update.message.reply_text(text)


# =====================================
# CPU
# =====================================

async def cpu(update: Update, context: ContextTypes.DEFAULT_TYPE):

    if not await security_check(update, context):
        return

    usage = psutil.cpu_percent(interval=1)

    await update.message.reply_text(
        f"""
⚡ CPU MONITOR

Processor:
{get_cpu_name()}

Cores: {psutil.cpu_count()}

Usage: {usage}%

{bar(usage)}
"""
    )


# =====================================
# RAM
# =====================================

async def ram(update: Update, context: ContextTypes.DEFAULT_TYPE):

    if not await security_check(update, context):
        return

    m = psutil.virtual_memory()

    await update.message.reply_text(
        f"""
🧠 RAM MONITOR

Total: {gb(m.total)}

Used: {gb(m.used)}

Available: {gb(m.available)}

Usage: {m.percent}%

{bar(m.percent)}
"""
    )


# =====================================
# DISK
# =====================================

async def disk(update: Update, context: ContextTypes.DEFAULT_TYPE):

    if not await security_check(update, context):
        return

    d = psutil.disk_usage("/")

    await update.message.reply_text(
        f"""
💾 STORAGE MONITOR

Total: {gb(d.total)}

Used: {gb(d.used)}

Free: {gb(d.free)}

Usage: {d.percent}%

{bar(d.percent)}
"""
    )


# =====================================
# UPTIME
# =====================================

async def uptime(update: Update, context: ContextTypes.DEFAULT_TYPE):

    if not await security_check(update, context):
        return

    await update.message.reply_text(
        f"""
⏱ SERVER UPTIME

{get_uptime()}

🟢 Server is running.
"""
    )


# =====================================
# NETWORK
# =====================================

async def network(update: Update, context: ContextTypes.DEFAULT_TYPE):

    if not await security_check(update, context):
        return

    first = psutil.net_io_counters()

    await asyncio.sleep(1)

    second = psutil.net_io_counters()

    download = (
        second.bytes_recv - first.bytes_recv
    ) / 1024

    upload = (
        second.bytes_sent - first.bytes_sent
    ) / 1024

    await update.message.reply_text(
        f"""
🌐 NETWORK MONITOR

📥 Download:
{download:.2f} KB/s

📤 Upload:
{upload:.2f} KB/s

📦 Total Received:
{gb(second.bytes_recv)}

📦 Total Sent:
{gb(second.bytes_sent)}

🟢 Network Active
"""
    )


# =====================================
# PROCESSES
# =====================================

async def process(update: Update, context: ContextTypes.DEFAULT_TYPE):

    if not await security_check(update, context):
        return

    processes = []

    for p in psutil.process_iter(
        ["pid", "name", "memory_percent"]
    ):

        try:

            processes.append(p.info)

        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue

    processes.sort(
        key=lambda x: x.get("memory_percent") or 0,
        reverse=True
    )

    result = "📊 TOP PROCESSES\n\n"

    for p in processes[:10]:

        result += (
            f"🔹 {p['name']}\n"
            f"PID: {p['pid']}\n"
            f"RAM: {p['memory_percent'] or 0:.2f}%\n\n"
        )

    await update.message.reply_text(result)


# =====================================
# SERVICES
# =====================================

async def services(update: Update, context: ContextTypes.DEFAULT_TYPE):

    if not await security_check(update, context):
        return

    count = len(psutil.pids())

    await update.message.reply_text(
        f"""
⚙️ SYSTEM PROCESSES

Running Processes: {count}

CPU: {psutil.cpu_percent()}%

RAM: {psutil.virtual_memory().percent}%

🟢 System Operational
"""
    )


# =====================================
# HELP
# =====================================

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):

    if not await security_check(update, context):
        return

    await update.message.reply_text(
        """
🚀 AWS SERVER MONITOR

📊 MONITORING

/status - Full server report

/cpu - CPU information

/ram - RAM information

/disk - Storage information

/uptime - Server uptime

/network - Network speed

/process - Top processes

/services - Process statistics

/help - Show commands

━━━━━━━━━━━━━━━━━━

🔐 ACCESS PROTECTED

👤 Private administrator access only.

🟢 Monitoring System Active
"""
    )


# =====================================
# ERROR HANDLER
# =====================================

async def error_handler(update, context):

    logger.error(
        "An error occurred",
        exc_info=context.error
    )


# =====================================
# MAIN
# =====================================

def main():

    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("status", status))
    app.add_handler(CommandHandler("cpu", cpu))
    app.add_handler(CommandHandler("ram", ram))
    app.add_handler(CommandHandler("disk", disk))
    app.add_handler(CommandHandler("uptime", uptime))
    app.add_handler(CommandHandler("network", network))
    app.add_handler(CommandHandler("process", process))
    app.add_handler(CommandHandler("services", services))
    app.add_handler(CommandHandler("help", help_command))

    app.add_error_handler(error_handler)

    logger.info("AWS MONITOR STARTED")

    app.run_polling(
        drop_pending_updates=True
    )


if __name__ == "__main__":
    main()