import discord
from discord import app_commands
from discord.ext import commands
import os
import asyncio
from flask import Flask
from threading import Thread

# ==========================================
# 1. نظام الـ Keep-Alive (التشغيل المستمر)
# ==========================================
app = Flask('')

@app.route('/api/keepalive')
def home():
    return {"status": "ok"}, 200

def run():
    app.run(host='0.0.0.0', port=5000)

def keep_alive():
    t = Thread(target=run)
    t.start()

# ==========================================
# 2. إعدادات البوت والـ Intents الخاصة بالتيكت
# ==========================================
intents = discord.Intents.default()
intents.message_content = True
intents.members = True
bot = commands.Bot(command_prefix="!", intents=intents)

# ==========================================
# 3. استمارة "صنع فريق" (الـ Modal بـ 5 أسئلة)
# ==========================================
class TeamModal(discord.ui.Modal, title="📝 استمارة إنشاء فريق جديد"):
    q1 = discord.ui.TextInput(label="هدف تأسيس الفريق", style=discord.TextStyle.paragraph, placeholder="اكتب هدفك هنا...", required=True)
    q2 = discord.ui.TextInput(label="اسم الفريق", style=discord.TextStyle.short, placeholder="مثال: EGO Warriors", required=True)
    q3 = discord.ui.TextInput(label="شعار الفريق", style=discord.TextStyle.short, placeholder="رابط الشعار أو وصفه", required=True)
    q4 = discord.ui.TextInput(label="هل عندك رانك؟ (إذا لا غير مقبول)", style=discord.TextStyle.short, placeholder="اكتب رانكك الحالي هنا", required=True)
    q5 = discord.ui.TextInput(label="هل ستلعب مباراة من يوم إلى ثلاث؟", style=discord.TextStyle.short, placeholder="نعم / لا", required=True)

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        guild = interaction.guild
        
        overwrites = {
            guild.default_role: discord.PermissionOverwrite(read_messages=False),
            interaction.user: discord.PermissionOverwrite(read_messages=True, send_messages=True),
            guild.me: discord.PermissionOverwrite(read_messages=True, send_messages=True)
        }
        
        channel = await guild.create_text_channel(name=f"🤝-صنع-فريق-{interaction.user.name}", overwrites=overwrites)
        
        embed = discord.Embed(title="🤝 تذكرة إنشاء فريق جديد", color=discord.Color.blue())
        embed.add_field(name="👤 مقدم الطلب:", value=interaction.user.mention, inline=False)
        embed.add_field(name="📌 هدف تأسيس الفريق:", value=self.q1.value, inline=False)
        embed.add_field(name="📛 اسم الفريق:", value=self.q2.value, inline=False)
        embed.add_field(name="🖼️ شعار الفريق:", value=self.q3.value, inline=False)
        embed.add_field(name="🏅 الرانك:", value=self.q4.value, inline=False)
        embed.add_field(name="⏱️ الالتزام بالمباريات:", value=self.q5.value, inline=False)
        
        await channel.send(embed=embed, view=TicketCloseView())
        await interaction.followup.send(f"✅ تم فتح تذكرتك بنجاح: {channel.mention}", ephemeral=True)

# ==========================================
# 4. زر حذف وإغلاق التيكت
# ==========================================
class TicketCloseView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="حذف التيكت", style=discord.ButtonStyle.red, custom_id="close_ticket_btn")
    async def close_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message("⚠️ جاري حذف هذه التذكرة خلال لحظات...", ephemeral=True)
        await asyncio.sleep(2)
        await interaction.channel.delete()

# ==========================================
# 5. القائمة المنسدلة لاختيار قسم التيكت
# ==========================================
class TicketSelect(discord.ui.Select):
    def __init__(self):
        options = [
            discord.SelectOption(label="الدعم الفني", emoji="🛠️", description="للتواصل مع الدعم والمساعدة"),
            discord.SelectOption(label="التقييم", emoji="🌟", description="طلب تقييم مستواك أو فريقك"),
            discord.SelectOption(label="صنع فريق", emoji="🤝", description="تعبئة استمارة تأسيس فريق جديد"),
            discord.SelectOption(label="تقديم إدارة", emoji="👔", description="الانضمام لطاقم الإدارة"),
        ]
        super().__init__(placeholder="اختر قسم التذكرة من هنا...", min_values=1, max_values=1, options=options, custom_id="ticket_dropdown")

    async def callback(self, interaction: discord.Interaction):
        selection = self.values[0]
        
        if selection == "صنع فريق":
            await interaction.response.send_modal(TeamModal())
            return

        await interaction.response.defer(ephemeral=True)
        guild = interaction.guild
        
        overwrites = {
            guild.default_role: discord.PermissionOverwrite(read_messages=False),
            interaction.user: discord.PermissionOverwrite(read_messages=True, send_messages=True),
            guild.me: discord.PermissionOverwrite(read_messages=True, send_messages=True)
        }
        
        clean_name = selection.lower().replace(" ", "-")
        channel = await guild.create_text_channel(name=f"🎫-{clean_name}-{interaction.user.name}", overwrites=overwrites)
        
        embed = discord.Embed(title=f"📥 تذكرة: {selection}", color=discord.Color.green())
        if selection == "التقييم":
            embed.description = f"{interaction.user.mention} أهلاً بك في قسم التقييم. أظهر أفضل ما عندك، بالتوفيق! ✨"
        elif selection == "الدعم الفني":
            embed.description = f"مرحباً بك {interaction.user.mention} في الدعم الفني، يرجى كتابة مشكلتك هنا بوضوح وسيتم الرد عليك قريباً."
        elif selection == "تقديم إدارة":
            embed.description = f"مرحباً بك {interaction.user.mention}. يرجى كتابة خبراتك الإدارية السابقة وسبب تقديمك هنا."

        await channel.send(embed=embed, view=TicketCloseView())
        await interaction.followup.send(f"✅ تم فتح تذكرتك بنجاح: {channel.mention}", ephemeral=True)

class TicketView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)
        self.add_item(TicketSelect())

# ==========================================
# 6. تشغيل وتزامن البوت الجديد
# ==========================================
@bot.event
async def on_ready():
    print(f"Logged in as {bot.user.name} - Pure Ticket Bot Active!")
    bot.add_view(TicketView())
    bot.add_view(TicketCloseView())
    try:
        await bot.tree.sync()
        print("Ticket Commands Synced!")
    except Exception as e:
        print(f"Sync error: {e}")

# ==========================================
# 7. أمر الـ Setup لإرسال رسالة التيكت
# ==========================================
@bot.tree.command(name="setup-tickets", description="أنشئ رسالة نظام التذاكر بالقائمة المنسدلة")
@app_commands.checks.has_permissions(administrator=True)
async def setup_tickets(interaction: discord.Interaction):
    await interaction.response.defer(ephemeral=True)
    embed = discord.Embed(title="🎫 نظام التذاكر | Ticket System", color=discord.Color.dark_gray())
    embed.description = (
        "يرجى اختيار القسم المناسب من القائمة بالأسفل لإنشاء تذكرة خاصة بك تلقائياً.\n\n"
        "---------------------------------------\n"
        "🛠️ **الدعم الفني** : للاستفسارات والمشاكل العادية.\n"
        "🌟 **التقييم** : لتقييم مستواك داخل الكلان.\n"
        "🤝 **صنع فريق** : لتقديم استمارة إنشاء فريق جديد.\n"
        "👔 **تقديم إدارة** : للانضمام لفريق العمل.\n"
        "---------------------------------------\n\n"
        "💬 الرجاء عدم فتح تذاكر عشوائية لعدم تعرضك للمخالفة."
    )
    await interaction.channel.send(embed=embed, view=TicketView())
    await interaction.followup.send("✅ تم إرسال لوحة التذاكر بنجاح!", ephemeral=True)

# ==========================================
# 8. تشغيل البوت بالتوكن الجديد
# ==========================================
keep_alive()
token = os.environ.get('DISCORD_BOT_TOKEN', 'YOUR_BOT_TOKEN')
bot.run(token)
