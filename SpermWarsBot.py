import random
import time
from datetime import datetime, timedelta
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes
import json
import os

# ==================== КОНФИГУРАЦИЯ ====================
DATA_FILE = "dick_battle_data.json"


# ==================== ФУНКЦИИ ДАННЫХ ====================
def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, 'r') as f:
            return json.load(f)
    return {}


def save_data(data):
    with open(DATA_FILE, 'w') as f:
        json.dump(data, f, indent=2)


def generate_start_stats():
    """Генерация стартовых статов: сумма всегда 15 очков (4 стата)"""
    pool = 15

    libido = random.randint(2, 5)
    pool -= libido

    balls = random.randint(3, min(7, pool - 4))
    pool -= balls

    width_max = min(5, pool - 2)
    width = random.randint(2, width_max)
    pool -= width

    length = min(7, max(2, pool))

    return length, width, balls, libido


# ==================== КЛАСС ИГРОКА ====================
class Player:
    def __init__(self, user_id, username):
        self.user_id = str(user_id)
        self.username = username

        self.dick_length, self.dick_width, self.balls_diameter, self.libido = generate_start_stats()

        self.max_sperm_hp = 100
        self.sperm_hp = 100
        self.max_mana = self.balls_diameter * 10
        self.mana = self.max_mana

        self.money = 100

        # Статусы
        self.in_training = False
        self.training_end = None
        self.training_type = None
        self.in_battle = False
        self.battle_opponent = None
        self.in_work = False
        self.work_end = None
        self.work_type = None

        # Кулдауны
        self.last_shower_time = None  # Для контрастного душа

        # Восстановление
        self.last_hp_regen = time.time()
        self.hp_regen_per_minute = 1
        self.hp_regen_percent_per_minute = 0.5

    def get_attack_speed(self):
        return max(1, 16 - self.dick_length)

    def get_damage(self):
        return self.dick_width * 5

    def get_attack_cost(self):
        return self.dick_width * 3

    def get_crit_chance(self):
        return 0.05

    def get_mana_regen(self):
        return max(1, self.libido // 2)

    def get_hp_regen_per_minute(self):
        return self.hp_regen_per_minute + (self.max_sperm_hp * self.hp_regen_percent_per_minute / 100)

    def is_busy(self):
        return self.in_battle or self.in_training or self.in_work

    def can_shower(self):
        """Проверка кулдауна контрастного душа (60 минут)"""
        if self.last_shower_time is None:
            return True
        elapsed = (datetime.now() - self.last_shower_time).total_seconds()
        return elapsed >= 3600  # 60 минут

    def get_shower_cooldown_text(self):
        """Текст оставшегося кулдауна душа"""
        if self.can_shower():
            return "✅ Доступен"
        elapsed = (datetime.now() - self.last_shower_time).total_seconds()
        remaining = 3600 - elapsed
        minutes = int(remaining // 60)
        seconds = int(remaining % 60)
        return f"⏳ {minutes}м {seconds}с"

    def get_status_text(self):
        if self.in_battle:
            return "⚔️ В битве"
        elif self.in_training:
            remaining = self.training_end - datetime.now()
            hours = remaining.seconds // 3600
            minutes = (remaining.seconds % 3600) // 60

            training_names = {
                'train_jerk': '🖐️ Дрочка',
                'train_pump': '🏺 Помпа',
                'train_jelq': '💆 Джелкинг',
                'train_clamp': '🔒 Клэмпинг',
                'train_rings': '⭕ Кольца',
                'train_kegel_shaft': '🎯 Кегель ствола',
                'train_abstinence': '🙏 Воздержание',
                'train_balls_massage': '🥚 Массаж яичек',
                'train_contrast_shower': '🚿 Контрастный душ',
                'train_prostate_kegel': '🍑 Кегель простаты',
                'train_nutrition': '🥗 Питание',
                'train_meditation': '🧘 Медитация',
                'train_aphrodisiacs': '🦪 Афродизиаки',
                'train_visualization': '👁 Визуализация',
                'train_tantra': '🕉 Тантра'
            }
            train_name = training_names.get(self.training_type, '🏋️ Тренировка')
            return f"{train_name} ({hours}ч {minutes}м)"
        elif self.in_work:
            remaining = self.work_end - datetime.now()
            hours = remaining.seconds // 3600
            minutes = (remaining.seconds % 3600) // 60
            work_names = {
                'factory': '🏭 Завод',
                'strip': '💃 Стриптиз',
                'donor': '🔬 Донорство'
            }
            work_name = work_names.get(self.work_type, '💼 Работа')
            return f"{work_name} ({hours}ч {minutes}м)"
        else:
            return "🟢 Свободен"

    def to_dict(self):
        return {
            'user_id': self.user_id,
            'username': self.username,
            'dick_length': self.dick_length,
            'dick_width': self.dick_width,
            'balls_diameter': self.balls_diameter,
            'libido': self.libido,
            'max_sperm_hp': self.max_sperm_hp,
            'sperm_hp': self.sperm_hp,
            'mana': self.mana,
            'max_mana': self.max_mana,
            'money': self.money,
            'in_training': self.in_training,
            'training_end': self.training_end.isoformat() if self.training_end else None,
            'training_type': self.training_type,
            'in_work': self.in_work,
            'work_end': self.work_end.isoformat() if self.work_end else None,
            'work_type': self.work_type,
            'last_shower_time': self.last_shower_time.isoformat() if self.last_shower_time else None,
            'last_hp_regen': self.last_hp_regen
        }

    @classmethod
    def from_dict(cls, data):
        player = cls.__new__(cls)
        player.user_id = data['user_id']
        player.username = data['username']
        player.dick_length = data['dick_length']
        player.dick_width = data['dick_width']
        player.balls_diameter = data['balls_diameter']
        player.libido = data.get('libido', 3)
        player.max_sperm_hp = data['max_sperm_hp']
        player.sperm_hp = data['sperm_hp']
        player.mana = data['mana']
        player.max_mana = data['max_mana']
        player.money = data['money']
        player.in_training = data.get('in_training', False)
        player.training_end = datetime.fromisoformat(data['training_end']) if data.get('training_end') else None
        player.training_type = data.get('training_type')
        player.in_work = data.get('in_work', False)
        player.work_end = datetime.fromisoformat(data['work_end']) if data.get('work_end') else None
        player.work_type = data.get('work_type')
        player.last_shower_time = datetime.fromisoformat(data['last_shower_time']) if data.get(
            'last_shower_time') else None
        player.last_hp_regen = data.get('last_hp_regen', time.time())
        player.in_battle = False
        player.battle_opponent = None
        player.hp_regen_per_minute = 1
        player.hp_regen_percent_per_minute = 0.5
        return player


# ==================== ГЛОБАЛЬНЫЕ ДАННЫЕ ====================
players = {}
pending_battles = {}


def get_player(user_id, username):
    user_id = str(user_id)
    if user_id not in players:
        players[user_id] = Player(user_id, username)
        save_all_data()
    else:
        players[user_id].username = username

    player = players[user_id]

    if player.in_training and player.training_end:
        if datetime.now() >= player.training_end:
            player.in_training = False
            player.training_end = None
            player.training_type = None

    if player.in_work and player.work_end:
        if datetime.now() >= player.work_end:
            player.in_work = False
            player.work_end = None
            player.work_type = None

    regenerate_hp(player)

    return player


def regenerate_hp(player):
    if player.sperm_hp >= player.max_sperm_hp:
        player.last_hp_regen = time.time()
        return

    current_time = time.time()
    minutes_passed = (current_time - player.last_hp_regen) / 60

    if minutes_passed > 0:
        total_regen = int(minutes_passed * player.get_hp_regen_per_minute())

        if total_regen > 0:
            player.sperm_hp = min(player.max_sperm_hp, player.sperm_hp + total_regen)
            player.last_hp_regen = current_time


def save_all_data():
    data = {uid: player.to_dict() for uid, player in players.items()}
    save_data(data)


loaded_data = load_data()
for uid, pdata in loaded_data.items():
    try:
        players[uid] = Player.from_dict(pdata)
    except Exception as e:
        print(f"Ошибка загрузки игрока {uid}: {e}")


# ==================== СИМУЛЯЦИЯ БОЯ ====================
async def simulate_battle(player1_id, player2_id, bet, context):
    p1 = players[player1_id]
    p2 = players[player2_id]

    p1.mana = p1.max_mana
    p2.mana = p2.max_mana

    battle_log = []
    battle_log.append("⚔️ **БИТВА НАЧИНАЕТСЯ!** ⚔️\n")

    battle_log.append(f"🔵 **{p1.username}**")
    battle_log.append(
        f"   📏 Длина: {p1.dick_length} см | 📐 Ширина: {p1.dick_width} см | 🥚 Яички: {p1.balls_diameter} см")
    battle_log.append(
        f"   🔥 Либидо: {p1.libido} | ❤️ HP: {p1.sperm_hp}/{p1.max_sperm_hp} | 💧 Мана: {p1.mana}/{p1.max_mana}")
    battle_log.append(f"   ⚡ Скорость: атака каждые {p1.get_attack_speed()} раундов")
    battle_log.append(f"   💪 Урон: {p1.get_damage()} | 💧 Стоимость: {p1.get_attack_cost()} маны | 💥 Крит: 5%")
    battle_log.append(f"   🔄 Реген маны: {p1.get_mana_regen()}/раунд")

    battle_log.append(f"\n🔴 **{p2.username}**")
    battle_log.append(
        f"   📏 Длина: {p2.dick_length} см | 📐 Ширина: {p2.dick_width} см | 🥚 Яички: {p2.balls_diameter} см")
    battle_log.append(
        f"   🔥 Либидо: {p2.libido} | ❤️ HP: {p2.sperm_hp}/{p2.max_sperm_hp} | 💧 Мана: {p2.mana}/{p2.max_mana}")
    battle_log.append(f"   ⚡ Скорость: атака каждые {p2.get_attack_speed()} раундов")
    battle_log.append(f"   💪 Урон: {p2.get_damage()} | 💧 Стоимость: {p2.get_attack_cost()} маны | 💥 Крит: 5%")
    battle_log.append(f"   🔄 Реген маны: {p2.get_mana_regen()}/раунд")

    battle_log.append("\n" + "─" * 30 + "\n")

    p1_attack_timer = 1
    p2_attack_timer = 1
    round_num = 0
    max_rounds = 100

    while round_num < max_rounds and p1.sperm_hp > 0 and p2.sperm_hp > 0:
        round_num += 1

        p1.mana = min(p1.max_mana, p1.mana + p1.get_mana_regen())
        p2.mana = min(p2.max_mana, p2.mana + p2.get_mana_regen())

        if p1_attack_timer <= round_num and p2.sperm_hp > 0:
            perform_attack(p1, p2, "🔵", battle_log, round_num)
            p1_attack_timer = round_num + p1.get_attack_speed()

        if p2_attack_timer <= round_num and p1.sperm_hp > 0:
            perform_attack(p2, p1, "🔴", battle_log, round_num)
            p2_attack_timer = round_num + p2.get_attack_speed()

    battle_log.append("─" * 30)
    battle_log.append("\n🏁 **РЕЗУЛЬТАТ БИТВЫ:**")
    battle_log.append(f"🔵 {p1.username}: {max(0, p1.sperm_hp)}/{p1.max_sperm_hp} HP")
    battle_log.append(f"🔴 {p2.username}: {max(0, p2.sperm_hp)}/{p2.max_sperm_hp} HP\n")

    if p1.sperm_hp <= 0 and p2.sperm_hp <= 0:
        winner = None
        battle_log.append("🤝 **НИЧЬЯ!** Оба бойца исчерпали свои силы!")
    elif p1.sperm_hp <= 0:
        winner = p2
        battle_log.append(f"🏆 **ПОБЕДИТЕЛЬ: {p2.username}!**")
    else:
        winner = p1
        battle_log.append(f"🏆 **ПОБЕДИТЕЛЬ: {p1.username}!**")

    if winner:
        hp_bonus = min(20, winner.max_sperm_hp - winner.sperm_hp)
        if hp_bonus > 0:
            winner.sperm_hp += hp_bonus
            battle_log.append(f"💚 Победитель восстанавливает {hp_bonus} HP")

    if bet > 0:
        total_pot = bet * 2
        if winner:
            winner.money += total_pot
            battle_log.append(f"💰 {winner.username} забирает банк: {total_pot} монет!")
        else:
            p1.money += bet
            p2.money += bet
            battle_log.append("💰 Ничья! Ставки возвращены игрокам.")

    p1.in_battle = False
    p2.in_battle = False
    p1.battle_opponent = None
    p2.battle_opponent = None

    save_all_data()
    return "\n".join(battle_log)


def perform_attack(attacker, defender, emoji, log, round_num):
    attack_cost = attacker.get_attack_cost()

    if attacker.mana < attack_cost:
        log.append(f"Раунд {round_num}: {emoji} {attacker.username} — недостаточно маны!")
        return

    attacker.mana -= attack_cost
    base_damage = attacker.get_damage()
    is_crit = random.random() < attacker.get_crit_chance()

    if is_crit:
        damage = base_damage * 2
        log.append(f"Раунд {round_num}: {emoji} 💥 **КРИТ!** {attacker.username} наносит {damage} урона!")
    else:
        variation = random.uniform(0.8, 1.2)
        damage = int(base_damage * variation)
        log.append(
            f"Раунд {round_num}: {emoji} {attacker.username} наносит {damage} урона | 💧 мана: {attacker.mana}/{attacker.max_mana}")

    defender.sperm_hp -= damage

    if defender.sperm_hp <= 0:
        log.append(f"   💀 {defender.username} теряет сознание!")


# ==================== КОМАНДЫ БОТА ====================
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    player = get_player(user.id, user.username or user.first_name)

    text = f"""🍆 **БИТВЫ ПЕНИСАМИ** 🍆

Привет, **{player.username}**!

📊 **Твои характеристики:**
• 📏 Длина: **{player.dick_length} см** (скорость: каждые {player.get_attack_speed()} раундов)
• 📐 Ширина: **{player.dick_width} см** (урон: {player.get_damage()}, стоимость: {player.get_attack_cost()} маны)
• 🥚 Яички: **{player.balls_diameter} см** (мана: {player.max_mana})
• 🔥 Либидо: **{player.libido}** (реген маны: {player.get_mana_regen()}/раунд)
• ❤️ Бак спермы: **{player.sperm_hp}/{player.max_sperm_hp}** HP
• 💰 Деньги: **{player.money}**

🔄 **Восстановление HP:** {player.get_hp_regen_per_minute():.1f} HP/мин
🔄 **Реген маны в бою:** {player.get_mana_regen()}/раунд

📌 **Статус:** {player.get_status_text()}

🎮 **Команды:**
⚔️ /battle [ставка] — вызвать на битву
🛒 /shop — магазин
🏋️ /train — тренировки
💼 /work — заработок
📊 /profile — профиль
🏆 /top — рейтинг"""

    await update.message.reply_text(text, parse_mode='Markdown')
    try:
        await update.message.delete()
    except:
        pass


async def profile(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    player = get_player(user.id, user.username or user.first_name)

    text = f"""👤 **Профиль {player.username}**

📊 **Характеристики:**
• 📏 Длина: **{player.dick_length} см**
  └ Скорость атаки: каждые **{player.get_attack_speed()}** раундов
• 📐 Ширина: **{player.dick_width} см**
  └ Урон: **{player.get_damage()}** | Стоимость: **{player.get_attack_cost()}** маны
• 🥚 Яички: **{player.balls_diameter} см**
  └ Мана: **{player.max_mana}**
• 🔥 Либидо: **{player.libido}**
  └ Реген маны в бою: **{player.get_mana_regen()}**/раунд
• ❤️ ХП: **{player.sperm_hp}/{player.max_sperm_hp}**
  └ Восстановление: **{player.get_hp_regen_per_minute():.1f}** HP/мин
• 💥 Крит: **5%** (×2 урона)
• 🚿 Контрастный душ: {player.get_shower_cooldown_text()}

💰 **Деньги:** {player.money}
📌 **Статус:** {player.get_status_text()}"""

    await update.message.reply_text(text, parse_mode='Markdown')
    try:
        await update.message.delete()
    except:
        pass


async def battle(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user

    if not update.message.reply_to_message:
        msg = await update.message.reply_text("❌ Ответьте на сообщение игрока, которого хотите вызвать на битву!")
        try:
            await update.message.delete()
        except:
            pass
        return

    opponent_user = update.message.reply_to_message.from_user

    if opponent_user.id == user.id:
        msg = await update.message.reply_text("❌ Нельзя сражаться с самим собой!")
        try:
            await update.message.delete()
        except:
            pass
        return

    if opponent_user.is_bot:
        msg = await update.message.reply_text("❌ Нельзя вызывать ботов на битву!")
        try:
            await update.message.delete()
        except:
            pass
        return

    args = context.args
    bet = 0
    if args:
        try:
            bet = int(args[0])
            if bet < 0:
                msg = await update.message.reply_text("❌ Ставка не может быть отрицательной!")
                try:
                    await update.message.delete()
                except:
                    pass
                return
        except:
            msg = await update.message.reply_text("❌ Неверная сумма ставки!")
            try:
                await update.message.delete()
            except:
                pass
            return

    player1 = get_player(user.id, user.username or user.first_name)
    player2 = get_player(opponent_user.id, opponent_user.username or opponent_user.first_name)

    if player1.is_busy():
        msg = await update.message.reply_text(f"❌ Вы сейчас заняты! ({player1.get_status_text()})")
        try:
            await update.message.delete()
        except:
            pass
        return
    if player2.is_busy():
        msg = await update.message.reply_text(f"❌ Соперник сейчас занят! ({player2.get_status_text()})")
        try:
            await update.message.delete()
        except:
            pass
        return
    if player1.money < bet:
        msg = await update.message.reply_text(f"❌ У вас недостаточно денег! Нужно {bet}💰, у вас {player1.money}💰")
        try:
            await update.message.delete()
        except:
            pass
        return
    if player2.money < bet:
        msg = await update.message.reply_text(f"❌ У соперника недостаточно денег для ставки!")
        try:
            await update.message.delete()
        except:
            pass
        return

    pending_battles[str(user.id)] = {
        'target_id': opponent_user.id,
        'bet': bet,
        'timestamp': datetime.now()
    }

    keyboard = [
        [
            InlineKeyboardButton("✅ Принять", callback_data=f'accept_{user.id}_{bet}'),
            InlineKeyboardButton("❌ Отказаться", callback_data=f'decline_{user.id}')
        ]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    battle_info = f"на **{bet * 2}** монет" if bet > 0 else "**без ставки**"

    await update.message.reply_text(
        f"⚔️ **ВЫЗОВ НА БИТВУ!**\n\n"
        f"**{player1.username}** вызывает **{player2.username}** {battle_info}!\n\n"
        f"📏 Длина: {player1.dick_length} см vs {player2.dick_length} см\n"
        f"📐 Ширина: {player1.dick_width} см vs {player2.dick_width} см\n"
        f"🥚 Яички: {player1.balls_diameter} см vs {player2.balls_diameter} см\n"
        f"🔥 Либидо: {player1.libido} vs {player2.libido}\n\n"
        f"Ожидание ответа...",
        parse_mode='Markdown',
        reply_markup=reply_markup
    )
    try:
        await update.message.delete()
    except:
        pass


async def battle_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user = query.from_user
    data = query.data

    if data.startswith('accept_'):
        parts = data.split('_')
        challenger_id = parts[1]
        bet = int(parts[2])

        if challenger_id not in pending_battles:
            await query.answer("❌ Вызов уже недействителен!", show_alert=True)
            await query.edit_message_text("❌ Вызов уже недействителен!")
            return

        pending = pending_battles[challenger_id]

        if pending['target_id'] != user.id:
            await query.answer("❌ Этот вызов предназначен не вам!", show_alert=True)
            return

        if str(user.id) == challenger_id:
            await query.answer("❌ Нельзя принять собственный вызов!", show_alert=True)
            return

        elapsed = (datetime.now() - pending['timestamp']).total_seconds()
        if elapsed > 600:
            del pending_battles[challenger_id]
            await query.answer("❌ Время вызова истекло!", show_alert=True)
            await query.edit_message_text("❌ Время вызова истекло!")
            return

        player1 = get_player(challenger_id, "")
        player2 = get_player(str(user.id), user.username or user.first_name)

        if player1.is_busy():
            await query.answer("❌ Вызывающий игрок занят!", show_alert=True)
            await query.edit_message_text(f"❌ Вызывающий игрок занят! ({player1.get_status_text()})")
            del pending_battles[challenger_id]
            return
        if player2.is_busy():
            await query.answer("❌ Вы сейчас заняты!", show_alert=True)
            await query.edit_message_text(f"❌ Вы сейчас заняты! ({player2.get_status_text()})")
            del pending_battles[challenger_id]
            return
        if player1.money < bet or player2.money < bet:
            await query.answer("❌ Недостаточно денег для ставки!", show_alert=True)
            await query.edit_message_text("❌ Недостаточно денег для ставки!")
            del pending_battles[challenger_id]
            return

        player1.money -= bet
        player2.money -= bet
        player1.in_battle = True
        player2.in_battle = True
        player1.battle_opponent = player2.user_id
        player2.battle_opponent = player1.user_id

        save_all_data()
        del pending_battles[challenger_id]

        await query.edit_message_text(
            f"⚔️ **БИТВА НАЧИНАЕТСЯ!**\n"
            f"🔵 {player1.username} vs 🔴 {player2.username}\n"
            f"💰 Банк: {bet * 2} монет\n"
            f"Просчёт боя...",
            parse_mode='Markdown'
        )

        result = await simulate_battle(player1.user_id, player2.user_id, bet, context)

        for chunk in [result[i:i + 4000] for i in range(0, len(result), 4000)]:
            await query.message.reply_text(chunk, parse_mode='Markdown')

    elif data.startswith('decline_'):
        challenger_id = data.split('_')[1]

        pending = pending_battles.get(challenger_id)
        if pending and pending['target_id'] != user.id:
            await query.answer("❌ Этот вызов не для вас!", show_alert=True)
            return

        if challenger_id in pending_battles:
            del pending_battles[challenger_id]
        await query.edit_message_text("❌ Вызов отклонён.")


# ==================== РАБОТА ====================
WORKS = {
    'factory': {
        'name': '🏭 Смена на заводе',
        'duration': 30,
        'money_min': 10,
        'money_max': 30,
        'hp_cost': 0,
        'description': 'Работа у станка на заводе фаллоимитаторов. Скучно, но стабильно.'
    },
    'strip': {
        'name': '💃 Стриптиз',
        'duration': 15,
        'money_min': 5,
        'money_max': 25,
        'hp_cost': 0,
        'description': 'Выступление перед публикой. Можно получить больше чаевых.'
    },
    'donor': {
        'name': '🔬 Донорство спермы',
        'duration': 10,
        'money_min': 15,
        'money_max': 20,
        'hp_cost': 10,
        'description': 'Сдача биоматериала в банк спермы. Быстро, но тратит 10 HP.'
    }
}


async def work(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    player = get_player(user.id, user.username or user.first_name)

    if player.is_busy():
        msg = await update.message.reply_text(f"❌ Вы сейчас заняты! ({player.get_status_text()})")
        try:
            await update.message.delete()
        except:
            pass
        return

    keyboard = []
    for work_id, work_data in WORKS.items():
        hours = work_data['duration'] // 60
        minutes = work_data['duration'] % 60
        duration_str = f"{hours}ч " if hours > 0 else ""
        duration_str += f"{minutes}м" if minutes > 0 else ""

        hp_info = f" | -{work_data['hp_cost']} HP" if work_data['hp_cost'] > 0 else ""

        button_text = f"{work_data['name']} ({duration_str}) {work_data['money_min']}-{work_data['money_max']}💰{hp_info}"
        keyboard.append([InlineKeyboardButton(button_text, callback_data=f'work_{work_id}')])

    keyboard.append([InlineKeyboardButton("❌ Отмена", callback_data='work_cancel')])
    reply_markup = InlineKeyboardMarkup(keyboard)

    await update.message.reply_text(
        "💼 **РАБОТА**\n\n"
        "Выбери способ заработка.\n"
        "⚠️ Во время работы нельзя сражаться или тренироваться!\n"
        "⏰ Работа занимает реальное время.",
        reply_markup=reply_markup,
        parse_mode='Markdown'
    )
    try:
        await update.message.delete()
    except:
        pass


async def work_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user = query.from_user
    player = get_player(user.id, user.username or user.first_name)

    if query.data == 'work_cancel':
        await query.delete_message()
        return

    if player.is_busy():
        await query.answer("❌ Вы сейчас заняты!", show_alert=True)
        return

    if query.data.startswith('work_'):
        work_id = query.data.replace('work_', '')

        if work_id not in WORKS:
            await query.edit_message_text("❌ Неизвестная работа!")
            return

        work_data = WORKS[work_id]

        if work_data['hp_cost'] > 0:
            if player.sperm_hp <= work_data['hp_cost']:
                await query.answer(
                    f"❌ Недостаточно ХП! Нужно минимум {work_data['hp_cost'] + 1} HP, у вас {player.sperm_hp} HP.",
                    show_alert=True
                )
                return

            keyboard = [
                [
                    InlineKeyboardButton("✅ Да, потратить HP", callback_data=f'work_confirm_{work_id}'),
                    InlineKeyboardButton("❌ Отмена", callback_data='work_cancel')
                ]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            await query.edit_message_text(
                f"⚠️ **Подтверждение**\n\n"
                f"Донорство спермы потратит **{work_data['hp_cost']} HP**.\n"
                f"У вас сейчас **{player.sperm_hp}/{player.max_sperm_hp} HP**.\n\n"
                f"Продолжить?",
                reply_markup=reply_markup,
                parse_mode='Markdown'
            )
            return

        await start_work(query, player, work_id, work_data, context)


async def work_confirm_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user = query.from_user
    player = get_player(user.id, user.username or user.first_name)

    if query.data.startswith('work_confirm_'):
        work_id = query.data.replace('work_confirm_', '')

        if work_id not in WORKS:
            await query.edit_message_text("❌ Неизвестная работа!")
            return

        work_data = WORKS[work_id]

        if work_data['hp_cost'] > 0 and player.sperm_hp <= work_data['hp_cost']:
            await query.answer("❌ Недостаточно ХП!", show_alert=True)
            await query.edit_message_text(f"❌ Недостаточно ХП! Нужно {work_data['hp_cost'] + 1} HP.")
            return

        await start_work(query, player, work_id, work_data, context)


async def start_work(query, player, work_id, work_data, context):
    if work_data['hp_cost'] > 0:
        player.sperm_hp -= work_data['hp_cost']

    player.in_work = True
    player.work_end = datetime.now() + timedelta(minutes=work_data['duration'])
    player.work_type = work_id
    save_all_data()

    hours = work_data['duration'] // 60
    minutes = work_data['duration'] % 60
    duration_str = f"{hours}ч " if hours > 0 else ""
    duration_str += f"{minutes}м" if minutes > 0 else ""

    context.job_queue.run_once(
        work_complete,
        timedelta(minutes=work_data['duration']),
        data={
            'user_id': player.user_id,
            'work_id': work_id,
            'chat_id': query.message.chat_id
        }
    )

    # Удаляем сообщение выбора и отправляем новое о начале
    await query.delete_message()
    await query.message.reply_text(
        f"💼 **Работа начата!**\n\n"
        f"**{work_data['name']}**\n"
        f"📝 {work_data['description']}\n"
        f"⏰ Длительность: **{duration_str}**\n"
        f"💰 Ожидаемый доход: **{work_data['money_min']}-{work_data['money_max']}** монет\n"
        f"{'❤️ Потрачено HP: ' + str(work_data['hp_cost']) if work_data['hp_cost'] > 0 else ''}\n\n"
        f"Закончится в: {(datetime.now() + timedelta(minutes=work_data['duration'])).strftime('%H:%M:%S')}",
        parse_mode='Markdown'
    )


async def work_complete(context: ContextTypes.DEFAULT_TYPE):
    data = context.job.data
    user_id = data['user_id']
    work_id = data['work_id']
    chat_id = data['chat_id']

    if user_id not in players:
        return

    player = players[user_id]

    if not player.in_work:
        return

    work_data = WORKS.get(work_id)
    if not work_data:
        return

    player.in_work = False
    player.work_end = None
    player.work_type = None

    money = random.randint(work_data['money_min'], work_data['money_max'])
    player.money += money

    save_all_data()

    msg_parts = [
        f"💼 **Работа завершена!**",
        f"👤 {player.username}",
        f"{work_data['name']}",
        f"💰 Заработано: **{money}** монет",
        f"💳 Баланс: **{player.money}** монет"
    ]

    await context.bot.send_message(
        chat_id=chat_id,
        text="\n".join(msg_parts),
        parse_mode='Markdown'
    )


# ==================== МАГАЗИН ====================
async def shop(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton("🏥 Восстановление ХП", callback_data='shop_heal')],
        [InlineKeyboardButton("🔧 Операции", callback_data='shop_ops')],
        [InlineKeyboardButton("❌ Закрыть", callback_data='shop_close')]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text("🛒 **МАГАЗИН**", reply_markup=reply_markup, parse_mode='Markdown')
    try:
        await update.message.delete()
    except:
        pass


async def shop_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user = query.from_user
    player = get_player(user.id, user.username or user.first_name)

    if query.data == 'shop_heal':
        heal_small_total = 15 + int(player.max_sperm_hp * 0.10)
        heal_med_total = 40 + int(player.max_sperm_hp * 0.25)

        keyboard = [
            [InlineKeyboardButton(f"📖 Порножурнал (+{heal_small_total} HP) — 20💰", callback_data='heal_small')],
            [InlineKeyboardButton(f"🎬 Порнофильм (+{heal_med_total} HP) — 50💰", callback_data='heal_med')],
            [InlineKeyboardButton(f"💃 Стрипклуб (полное HP) — 100💰", callback_data='heal_full')],
            [InlineKeyboardButton("⬅️ Назад", callback_data='shop_back')]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.edit_message_text(
            f"🏥 **ВОССТАНОВЛЕНИЕ ХП**\n\n"
            f"Ваше ХП: {player.sperm_hp}/{player.max_sperm_hp}\n"
            f"Восстановление = плоское + % от максимума",
            reply_markup=reply_markup,
            parse_mode='Markdown'
        )

    elif query.data == 'shop_ops':
        keyboard = [
            [InlineKeyboardButton("📏 Увеличить длину — 200💰", callback_data='op_len_up')],
            [InlineKeyboardButton("📏 Уменьшить длину — 100💰", callback_data='op_len_down')],
            [InlineKeyboardButton("📐 Увеличить ширину — 200💰", callback_data='op_wid_up')],
            [InlineKeyboardButton("📐 Уменьшить ширину — 100💰", callback_data='op_wid_down')],
            [InlineKeyboardButton("🥚 Увеличить яички — 500💰", callback_data='op_balls_up')],
            [InlineKeyboardButton("🔥 Увеличить либидо — 400💰", callback_data='op_libido_up')],
            [InlineKeyboardButton("⬅️ Назад", callback_data='shop_back')]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.edit_message_text("🔧 **ОПЕРАЦИИ**", reply_markup=reply_markup, parse_mode='Markdown')

    elif query.data == 'shop_back':
        keyboard = [
            [InlineKeyboardButton("🏥 Восстановление ХП", callback_data='shop_heal')],
            [InlineKeyboardButton("🔧 Операции", callback_data='shop_ops')],
            [InlineKeyboardButton("❌ Закрыть", callback_data='shop_close')]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.edit_message_text("🛒 **МАГАЗИН**", reply_markup=reply_markup, parse_mode='Markdown')

    elif query.data == 'heal_small':
        if player.money < 20:
            await query.edit_message_text(f"❌ Недостаточно денег! Нужно 20💰, у вас {player.money}💰")
            return
        player.money -= 20
        heal = 15 + int(player.max_sperm_hp * 0.10)
        player.sperm_hp = min(player.max_sperm_hp, player.sperm_hp + heal)
        save_all_data()
        await query.edit_message_text(f"✅ Восстановлено {heal} HP! Текущее ХП: {player.sperm_hp}/{player.max_sperm_hp}")

    elif query.data == 'heal_med':
        if player.money < 50:
            await query.edit_message_text(f"❌ Недостаточно денег! Нужно 50💰, у вас {player.money}💰")
            return
        player.money -= 50
        heal = 40 + int(player.max_sperm_hp * 0.25)
        player.sperm_hp = min(player.max_sperm_hp, player.sperm_hp + heal)
        save_all_data()
        await query.edit_message_text(f"✅ Восстановлено {heal} HP! Текущее ХП: {player.sperm_hp}/{player.max_sperm_hp}")

    elif query.data == 'heal_full':
        if player.money < 100:
            await query.edit_message_text(f"❌ Недостаточно денег! Нужно 100💰, у вас {player.money}💰")
            return
        player.money -= 100
        healed = player.max_sperm_hp - player.sperm_hp
        player.sperm_hp = player.max_sperm_hp
        save_all_data()
        await query.edit_message_text(f"✅ Полное восстановление! (+{healed} HP)")

    elif query.data.startswith('op_'):
        op = query.data[3:]
        costs = {
            'len_up': 200, 'len_down': 100,
            'wid_up': 200, 'wid_down': 100,
            'balls_up': 500, 'libido_up': 400
        }

        if op not in costs:
            return

        cost = costs[op]
        if player.money < cost:
            await query.edit_message_text(f"❌ Недостаточно денег! Нужно {cost}💰, у вас {player.money}💰")
            return

        player.money -= cost

        if op == 'len_up':
            increase = random.randint(1, 3)
            player.dick_length += increase
            await query.edit_message_text(
                f"✅ Длина увеличена на **{increase} см**!\n"
                f"Текущая длина: **{player.dick_length} см**\n"
                f"Скорость атаки: каждые **{player.get_attack_speed()}** раундов",
                parse_mode='Markdown'
            )
        elif op == 'len_down':
            decrease = random.randint(1, 3)
            player.dick_length = max(2, player.dick_length - decrease)
            await query.edit_message_text(
                f"✅ Длина уменьшена на **{decrease} см**!\n"
                f"Текущая длина: **{player.dick_length} см**\n"
                f"Скорость атаки: каждые **{player.get_attack_speed()}** раундов",
                parse_mode='Markdown'
            )
        elif op == 'wid_up':
            increase = random.randint(1, 2)
            player.dick_width += increase
            await query.edit_message_text(
                f"✅ Ширина увеличена на **{increase} см**!\n"
                f"Текущая ширина: **{player.dick_width} см**\n"
                f"Урон: **{player.get_damage()}** | Стоимость: **{player.get_attack_cost()}** маны",
                parse_mode='Markdown'
            )
        elif op == 'wid_down':
            decrease = random.randint(1, 2)
            player.dick_width = max(2, player.dick_width - decrease)
            await query.edit_message_text(
                f"✅ Ширина уменьшена на **{decrease} см**!\n"
                f"Текущая ширина: **{player.dick_width} см**\n"
                f"Урон: **{player.get_damage()}** | Стоимость: **{player.get_attack_cost()}** маны",
                parse_mode='Markdown'
            )
        elif op == 'balls_up':
            increase = random.randint(1, 2)
            player.balls_diameter += increase
            player.max_mana = player.balls_diameter * 10
            player.mana = player.max_mana
            await query.edit_message_text(
                f"✅ Яички увеличены на **{increase} см**!\n"
                f"Текущий диаметр: **{player.balls_diameter} см**\n"
                f"Максимальная мана: **{player.max_mana}**",
                parse_mode='Markdown'
            )
        elif op == 'libido_up':
            increase = random.randint(1, 2)
            player.libido += increase
            await query.edit_message_text(
                f"✅ Либидо увеличено на **{increase}**!\n"
                f"Текущее либидо: **{player.libido}**\n"
                f"Реген маны в бою: **{player.get_mana_regen()}**/раунд",
                parse_mode='Markdown'
            )

        save_all_data()

    elif query.data == 'shop_close':
        await query.delete_message()


# ==================== ТРЕНИРОВКИ ====================
TRAININGS = {
    # Длина
    'train_jerk': {
        'name': '🖐️ Дрочка руками',
        'stat': 'dick_length',
        'duration': 10,
        'gain_min': 1,
        'gain_max': 2,
        'description': 'Классическая ручная стимуляция для увеличения длины'
    },
    'train_jelq': {
        'name': '💆 Джелкинг (массаж)',
        'stat': 'dick_length',
        'duration': 15,
        'gain_min': 1,
        'gain_max': 3,
        'description': 'Специальная техника массажа для удлинения'
    },
    'train_pump': {
        'name': '🏺 Вакуумная помпа',
        'stat': 'dick_length',
        'duration': 20,
        'gain_min': 2,
        'gain_max': 4,
        'description': 'Использование специального прибора для растяжения тканей'
    },
    # Ширина
    'train_kegel_shaft': {
        'name': '🎯 Упражнения Кегеля для ствола',
        'stat': 'dick_width',
        'duration': 10,
        'gain_min': 1,
        'gain_max': 2,
        'description': 'Напряжение мышц для увеличения объёма ствола. Быстро и эффективно.'
    },
    'train_clamp': {
        'name': '🔒 Клэмпинг',
        'stat': 'dick_width',
        'duration': 15,
        'gain_min': 1,
        'gain_max': 3,
        'description': 'Техника пережатия для расширения кавернозных тел'
    },
    'train_rings': {
        'name': '⭕ Растяжка кольцами',
        'stat': 'dick_width',
        'duration': 20,
        'gain_min': 2,
        'gain_max': 3,
        'description': 'Постепенное растяжение специальными кольцами. Стабильный результат.'
    },
    # Яички
    'train_contrast_shower': {
        'name': '🚿 Контрастный душ',
        'stat': 'balls_diameter',
        'duration': 5,
        'gain_min': 1,
        'gain_max': 1,
        'description': 'Попеременное воздействие горячей и холодной воды. Быстро, но раз в час.',
        'cooldown': 60  # минут
    },
    'train_balls_massage': {
        'name': '🥚 Массаж яичек',
        'stat': 'balls_diameter',
        'duration': 10,
        'gain_min': 1,
        'gain_max': 2,
        'description': 'Бережный массаж для улучшения кровообращения'
    },
    'train_abstinence': {
        'name': '🙏 Воздержание',
        'stat': 'balls_diameter',
        'duration': 30,
        'gain_min': 2,
        'gain_max': 3,
        'description': 'Полный отказ от эякуляции для накопления энергии. Самый мощный метод.'
    },
    # ХП
    'train_prostate_kegel': {
        'name': '🍑 Кегель для простаты',
        'stat': 'max_sperm_hp',
        'duration': 10,
        'gain_min': 10,
        'gain_max': 15,
        'description': 'Укрепление мышц тазового дна для улучшения потенции'
    },
    'train_meditation': {
        'name': '🧘 Медитация на чакру Свадхистаны',
        'stat': 'max_sperm_hp',
        'duration': 15,
        'gain_min': 15,
        'gain_max': 20,
        'description': 'Духовная практика для накопления сексуальной энергии'
    },
    'train_nutrition': {
        'name': '🥗 Правильное питание',
        'stat': 'max_sperm_hp',
        'duration': 20,
        'gain_min': 15,
        'gain_max': 25,
        'description': 'Диета с цинком, селеном и витаминами для сперматогенеза'
    },
    # Либидо
    'train_aphrodisiacs': {
        'name': '🦪 Афродизиаки',
        'stat': 'libido',
        'duration': 10,
        'gain_min': 1,
        'gain_max': 2,
        'description': 'Устрицы, имбирь, женьшень — природные стимуляторы либидо'
    },
    'train_visualization': {
        'name': '👁 Визуализация',
        'stat': 'libido',
        'duration': 15,
        'gain_min': 1,
        'gain_max': 2,
        'description': 'Мысленное представление эротических сцен для повышения влечения'
    },
    'train_tantra': {
        'name': '🕉 Тантрические практики',
        'stat': 'libido',
        'duration': 20,
        'gain_min': 2,
        'gain_max': 3,
        'description': 'Древние техники управления сексуальной энергией'
    }
}


async def train(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    player = get_player(user.id, user.username or user.first_name)

    if player.is_busy():
        msg = await update.message.reply_text(f"❌ Вы сейчас заняты! ({player.get_status_text()})")
        try:
            await update.message.delete()
        except:
            pass
        return

    keyboard = [
        [InlineKeyboardButton("📏 Тренировки длины", callback_data='train_cat_length')],
        [InlineKeyboardButton("📐 Тренировки ширины", callback_data='train_cat_width')],
        [InlineKeyboardButton("🥚 Тренировки яичек", callback_data='train_cat_balls')],
        [InlineKeyboardButton("❤️ Тренировки ХП", callback_data='train_cat_hp')],
        [InlineKeyboardButton("🔥 Тренировки либидо", callback_data='train_cat_libido')],
        [InlineKeyboardButton("❌ Отмена", callback_data='train_cancel')]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text(
        "🏋️ **ТРЕНИРОВКИ**\n\n"
        "Выбери категорию тренировок.\n"
        "⚠️ Во время тренировки нельзя сражаться или работать!\n"
        "⏰ Тренировки занимают реальное время.",
        reply_markup=reply_markup,
        parse_mode='Markdown'
    )
    try:
        await update.message.delete()
    except:
        pass


async def train_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user = query.from_user
    player = get_player(user.id, user.username or user.first_name)

    if query.data == 'train_cancel':
        await query.delete_message()
        return

    if player.is_busy():
        await query.answer(f"❌ Вы сейчас заняты! ({player.get_status_text()})", show_alert=True)
        return

    if query.data.startswith('train_cat_'):
        category = query.data.replace('train_cat_', '')

        category_names = {
            'length': '📏 Тренировки длины',
            'width': '📐 Тренировки ширины',
            'balls': '🥚 Тренировки яичек',
            'hp': '❤️ Тренировки ХП',
            'libido': '🔥 Тренировки либидо'
        }

        stat_map = {
            'length': 'dick_length',
            'width': 'dick_width',
            'balls': 'balls_diameter',
            'hp': 'max_sperm_hp',
            'libido': 'libido'
        }

        target_stat = stat_map[category]

        keyboard = []
        for train_id, train_data in TRAININGS.items():
            if train_data['stat'] == target_stat:
                hours = train_data['duration'] // 60
                minutes = train_data['duration'] % 60
                duration_str = f"{hours}ч " if hours > 0 else ""
                duration_str += f"{minutes}м" if minutes > 0 else ""

                # Проверка кулдауна для душа
                cooldown_info = ""
                if train_id == 'train_contrast_shower' and not player.can_shower():
                    cooldown_info = f" [{player.get_shower_cooldown_text()}]"

                button_text = f"{train_data['name']} ({duration_str}) +{train_data['gain_min']}-{train_data['gain_max']}{cooldown_info}"
                keyboard.append([InlineKeyboardButton(button_text, callback_data=f'train_start_{train_id}')])

        keyboard.append([InlineKeyboardButton("⬅️ Назад к категориям", callback_data='train_back')])
        reply_markup = InlineKeyboardMarkup(keyboard)

        await query.edit_message_text(
            f"**{category_names[category]}**\n\nВыбери тренировку:",
            reply_markup=reply_markup,
            parse_mode='Markdown'
        )

    elif query.data == 'train_back':
        keyboard = [
            [InlineKeyboardButton("📏 Тренировки длины", callback_data='train_cat_length')],
            [InlineKeyboardButton("📐 Тренировки ширины", callback_data='train_cat_width')],
            [InlineKeyboardButton("🥚 Тренировки яичек", callback_data='train_cat_balls')],
            [InlineKeyboardButton("❤️ Тренировки ХП", callback_data='train_cat_hp')],
            [InlineKeyboardButton("🔥 Тренировки либидо", callback_data='train_cat_libido')],
            [InlineKeyboardButton("❌ Отмена", callback_data='train_cancel')]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.edit_message_text(
            "🏋️ **ТРЕНИРОВКИ**\n\n"
            "Выбери категорию тренировок.",
            reply_markup=reply_markup,
            parse_mode='Markdown'
        )

    elif query.data.startswith('train_start_'):
        train_id = query.data.replace('train_start_', '')

        if train_id not in TRAININGS:
            await query.edit_message_text("❌ Неизвестная тренировка!")
            return

        train_data = TRAININGS[train_id]

        # Проверка кулдауна для контрастного душа
        if train_id == 'train_contrast_shower':
            if not player.can_shower():
                await query.answer(f"❌ Контрастный душ недоступен! {player.get_shower_cooldown_text()}",
                                   show_alert=True)
                return
            player.last_shower_time = datetime.now()

        player.in_training = True
        player.training_end = datetime.now() + timedelta(minutes=train_data['duration'])
        player.training_type = train_id
        save_all_data()

        hours = train_data['duration'] // 60
        minutes = train_data['duration'] % 60
        duration_str = f"{hours}ч " if hours > 0 else ""
        duration_str += f"{minutes}м" if minutes > 0 else ""

        context.job_queue.run_once(
            training_complete,
            timedelta(minutes=train_data['duration']),
            data={
                'user_id': player.user_id,
                'train_id': train_id,
                'chat_id': query.message.chat_id
            }
        )

        # Удаляем сообщение выбора и отправляем новое
        await query.delete_message()
        await query.message.reply_text(
            f"🏋️ **Тренировка начата!**\n\n"
            f"**{train_data['name']}**\n"
            f"📝 {train_data['description']}\n"
            f"⏰ Длительность: **{duration_str}**\n"
            f"📈 Ожидаемый прирост: **+{train_data['gain_min']}-{train_data['gain_max']}**\n\n"
            f"Закончится в: {(datetime.now() + timedelta(minutes=train_data['duration'])).strftime('%H:%M:%S')}",
            parse_mode='Markdown'
        )


async def training_complete(context: ContextTypes.DEFAULT_TYPE):
    data = context.job.data
    user_id = data['user_id']
    train_id = data['train_id']
    chat_id = data['chat_id']

    if user_id not in players:
        return

    player = players[user_id]

    if not player.in_training:
        return

    train_data = TRAININGS.get(train_id)
    if not train_data:
        return

    player.in_training = False
    player.training_end = None
    player.training_type = None

    gain = random.randint(train_data['gain_min'], train_data['gain_max'])
    stat = train_data['stat']

    msg_parts = [
        f"🏁 **Тренировка завершена!**",
        f"👤 {player.username}",
        f"🏋️ {train_data['name']}"
    ]

    if stat == 'dick_length':
        player.dick_length += gain
        msg_parts.append(f"📏 Длина **+{gain} см** → теперь **{player.dick_length} см**")
        msg_parts.append(f"⚡ Скорость: атака каждые **{player.get_attack_speed()}** раундов")

    elif stat == 'dick_width':
        player.dick_width += gain
        msg_parts.append(f"📐 Ширина **+{gain} см** → теперь **{player.dick_width} см**")
        msg_parts.append(f"💪 Урон: **{player.get_damage()}** | 💧 Стоимость: **{player.get_attack_cost()}** маны")

    elif stat == 'balls_diameter':
        player.balls_diameter += gain
        player.max_mana = player.balls_diameter * 10
        player.mana = player.max_mana
        msg_parts.append(f"🥚 Яички **+{gain} см** → теперь **{player.balls_diameter} см**")
        msg_parts.append(f"💧 Мана: **{player.max_mana}**")

    elif stat == 'max_sperm_hp':
        player.max_sperm_hp += gain
        player.sperm_hp = min(player.sperm_hp + gain, player.max_sperm_hp)
        msg_parts.append(f"❤️ Макс ХП **+{gain}** → теперь **{player.max_sperm_hp}**")
        msg_parts.append(f"🔄 Восстановление: **{player.get_hp_regen_per_minute():.1f}** HP/мин")

    elif stat == 'libido':
        player.libido += gain
        msg_parts.append(f"🔥 Либидо **+{gain}** → теперь **{player.libido}**")
        msg_parts.append(f"🔄 Реген маны в бою: **{player.get_mana_regen()}**/раунд")

    save_all_data()

    await context.bot.send_message(
        chat_id=chat_id,
        text="\n".join(msg_parts),
        parse_mode='Markdown'
    )


# ==================== ТОП ИГРОКОВ ====================
async def top(update: Update, context: ContextTypes.DEFAULT_TYPE):
    sorted_players = sorted(players.values(), key=lambda p: p.money, reverse=True)[:10]

    if not sorted_players:
        await update.message.reply_text("Пока нет игроков!")
        return

    text = "🏆 **ТОП-10 ИГРОКОВ**\n\n"
    medals = ["🥇", "🥈", "🥉"] + ["▫️"] * 7

    for i, player in enumerate(sorted_players):
        text += f"{medals[i]} **{i + 1}.** {player.username}\n"
        text += f"   💰 {player.money} монет | 📏{player.dick_length}см 📐{player.dick_width}см 🥚{player.balls_diameter}см 🔥{player.libido}\n"

    await update.message.reply_text(text, parse_mode='Markdown')
    try:
        await update.message.delete()
    except:
        pass


# ==================== ПОМОЩЬ ====================
async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = """📚 **ПОМОЩЬ**

⚔️ **БИТВЫ:**
/battle [ставка] — ответьте на сообщение соперника
• Бой по обоюдному согласию
• Победитель забирает ставку ×2
• Реген маны в бою зависит от либидо

💼 **РАБОТА:**
/work — заработок денег
• 🏭 Завод (30 мин) — 10-30💰
• 💃 Стриптиз (15 мин) — 5-25💰
• 🔬 Донор спермы (10 мин) — 15-20💰 (-10 HP)

🛒 **МАГАЗИН:**
/shop — восстановление ХП и операции
• Операции: длина/ширина/яички/либидо

🏋️ **ТРЕНИРОВКИ:**
/train — прокачка статов (реальное время)
• Длина: дрочка, джелкинг, помпа
• Ширина: кегель, клэмпинг, кольца
• Яички: душ (кулдаун 1ч), массаж, воздержание
• ХП: кегель простаты, медитация, питание
• Либидо: афродизиаки, визуализация, тантра

🔄 ХП: 1 + 0.5% от макс в минуту
🔄 Мана в бою: либидо/2 за раунд"""

    await update.message.reply_text(text, parse_mode='Markdown')
    try:
        await update.message.delete()
    except:
        pass


# ==================== ОБРАБОТЧИК ОШИБОК ====================
async def error_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    print(f"Update {update} caused error {context.error}")


# ==================== ЗАПУСК БОТА ====================
def main():
    TOKEN = '8988974825:AAFBSDZgt_8HJO8kHvvGTsXUykJQ9_mnE7o'  # ⬅️ Твой токен

    # Используем вебхук вместо polling
    application = Application.builder().token(TOKEN).build()

    # Регистрируем обработчики
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("profile", profile))
    application.add_handler(CommandHandler("battle", battle))
    application.add_handler(CommandHandler("shop", shop))
    application.add_handler(CommandHandler("train", train))
    application.add_handler(CommandHandler("work", work))
    application.add_handler(CommandHandler("top", top))
    application.add_handler(CommandHandler("help", help_command))

    application.add_handler(CallbackQueryHandler(battle_callback, pattern='^(accept_|decline_)'))
    application.add_handler(CallbackQueryHandler(shop_callback, pattern='^(shop_|heal_|op_)'))
    application.add_handler(CallbackQueryHandler(train_callback, pattern='^train_'))
    application.add_handler(CallbackQueryHandler(work_callback, pattern='^work_'))
    application.add_handler(CallbackQueryHandler(work_confirm_callback, pattern='^work_confirm_'))

    application.add_error_handler(error_handler)

    # Flask для вебхука
    from flask import Flask, request
    import asyncio

    flask_app = Flask(__name__)

    @flask_app.route('/webhook', methods=['POST'])
    def webhook():
        if request.method == 'POST':
            update = Update.de_json(request.get_json(force=True), application.bot)
            application.update_queue.put_nowait(update)
        return 'OK'

    @flask_app.route('/')
    def index():
        return 'Bot is running!'

    # Запускаем polling в фоне + Flask
    async def start_polling():
        await application.initialize()
        await application.start()
        await application.updater.start_polling()

    import threading
    import os

    def run_polling():
        asyncio.run(start_polling())

    # Запускаем polling в отдельном потоке
    thread = threading.Thread(target=run_polling)
    thread.daemon = True
    thread.start()

    # Запускаем Flask
    port = int(os.environ.get('PORT', 8000))
    flask_app.run(host='0.0.0.0', port=port)


if __name__ == '__main__':
    main()