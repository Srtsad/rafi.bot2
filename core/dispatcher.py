from aiogram import Dispatcher

# =====================================================
# ОСНОВНЫЕ КОМАНДЫ
# =====================================================
from commands.start import router as start_router
from commands.menu import router as menu_router
from handlers.profile import router as profile_router
from commands.balance import router as balance_router
from commands.bank import router as bank_router
from commands.transfer import router as transfer_router
from commands.inventory import router as inventory_router
from commands.nick import router as nick_router
from commands.daily_bonus import router as daily_bonus_router
from commands.heist import router as heist_router
from commands.bitcoin import router as bitcoin_router
from commands.kazna import router as kazna_router
from commands.chat import router as chat_router
from commands.rp import router as rp_router
from commands.status import router as status_router
from commands.rating import router as rating_router
from commands.terms import router as terms_router
from commands.gym import gym_router
from utils.cheat_control import router as cheat_router
# =====================================================
# ИМУЩЕСТВО
# =====================================================
from commands.tax_loop import nalog_router
from commands.cars import router as cars_router
from commands.phones import router as phones_router
from commands.planes import router as planes_router
from commands.yachts import router as yachts_router
from commands.helicopters import router as helicopters_router
from commands.houses import router as houses_router
# =====================================================
# БИЗНЕСЫ
# =====================================================
from commands.business.security import security_router
from commands.business.larek import larek_router
from commands.business.store import store_router
from commands.business.vape_shop import vape_router
from commands.business.autosalon import autosalon_router
from commands.business.casinos import casinos_router
from commands.business.corporation import corp_router
from commands.check_business import business_router
from commands.business.withdraw import router as withdraw_router
# =====================================================
# ШАХТА
# =====================================================
from commands.ores_market import router as ores_market_router
from commands.ores_rate import router as ores_rate_router
from commands.mine.mine_dig import router as mine_dig_router
from commands.mine.energy import router as energy_router
from commands.mine.mine_menu import router as mine_menu_router
from commands.mine.refill_energy import router as refill_energy_router
# =====================================================
# ИГРЫ
# =====================================================
from commands.games.case_game import case_router as case_router
from commands.games.digger import router as digger_router
from commands.games.football import router as football_router
from commands.games.dice import router as dice_router
from commands.games.casino import router as casino_router
from commands.games.slot import router as slot_router
from commands.games.basketball import router as basketball_router
from commands.games.darts import router as darts_router
from commands.games.bowling import router as bowling_router
from commands.games.trade import router as trade_router
from commands.games.choose import choose_router
from commands.games.info import info_router
from commands.games.ball import ball_router
from commands.games.marry import marry_router
from commands.games.duel import duel_router
from commands.games.press import pressr_router
# =====================================================
# ТОПЫ
# =====================================================
from commands.top import router as top_router
# =====================================================
# ОХОТА
# =====================================================
from commands.hunt.loot_rate import router as loot_rate_router
from commands.hunt.hunt_help import router as hunt_help_router
from commands.hunt.hunt import router as hunt_router
# =====================================================
# КЛАНЫ
# =====================================================
from commands.klans.klans import klans_router
from commands.klans.klans_manage import klans_manage_router
from commands.klans.clan_war import clan_war_router as clan_war_router
# =====================================================
# ДОНАТ
# =====================================================

# =====================================================
# АДМИНКА
# =====================================================
from commands.admin.panel import panel_router
# =====================================================
# CALLBACK
# =====================================================
from handlers.callback_handler import router as callback_router
# =====================================================
# ПОДКЛЮЧЕНИЕ ROUTERS
# =====================================================
def setup_dispatcher(dp: Dispatcher):
    # =========================
    # ===== Меню / Основное =====
    # =========================
    dp.include_router(menu_router)

    # =========================
    # ===== Callback / Inline =====
    # =========================
    dp.include_router(callback_router)

    # =========================
    # ===== Админ =====
    # =========================
    dp.include_router(panel_router)

    # =========================
    # ===== Старт / Информация =====
    # =========================
    dp.include_router(start_router)
    dp.include_router(terms_router)
    dp.include_router(info_router)  # Инфо здесь, т.к. связано с общими сведениями
    dp.include_router(cheat_router)
    # =========================
    # ===== Профиль / Баланс / Банк =====
    # =========================
    dp.include_router(bitcoin_router)
    dp.include_router(profile_router)
    dp.include_router(balance_router)
    dp.include_router(bank_router)
    dp.include_router(transfer_router)
    dp.include_router(inventory_router)
    dp.include_router(daily_bonus_router)
    dp.include_router(nick_router)
    dp.include_router(status_router)
    dp.include_router(rating_router)
    dp.include_router(kazna_router)
    # =========================
    #  Имущество
    # =========================
    dp.include_router(nalog_router)
    dp.include_router(cars_router)
    dp.include_router(phones_router)
    dp.include_router(planes_router)
    dp.include_router(yachts_router)
    dp.include_router(helicopters_router)
    dp.include_router(houses_router)

    # =========================
    # ===== Бизнес / Корпорации =====
    # =========================
    dp.include_router(security_router)
    dp.include_router(store_router)
    dp.include_router(larek_router)
    dp.include_router(vape_router)
    dp.include_router(autosalon_router)
    dp.include_router(business_router)
    dp.include_router(corp_router)
    dp.include_router(withdraw_router)
    dp.include_router(casinos_router)

    # =========================
    # ===== Работа / Добыча =====
    # =========================
    dp.include_router(digger_router)
    dp.include_router(gym_router)
    dp.include_router(hunt_router)
    dp.include_router(hunt_help_router)
    dp.include_router(loot_rate_router)
    dp.include_router(mine_menu_router)
    dp.include_router(mine_dig_router)
    dp.include_router(ores_market_router)
    dp.include_router(ores_rate_router)
    dp.include_router(energy_router)
    dp.include_router(refill_energy_router)

    # =========================
    # ===== Игры =====
    # =========================
    dp.include_router(pressr_router)
    dp.include_router(case_router)
    dp.include_router(casino_router)
    dp.include_router(slot_router)
    dp.include_router(dice_router)
    dp.include_router(football_router)
    dp.include_router(basketball_router)
    dp.include_router(darts_router)
    dp.include_router(bowling_router)
    dp.include_router(duel_router)
    dp.include_router(heist_router)
    dp.include_router(trade_router)
    dp.include_router(choose_router)
    dp.include_router(ball_router)

    # =========================
    # ===== Социалка =====
    # =========================
    dp.include_router(klans_router)
    dp.include_router(klans_manage_router)
    dp.include_router(clan_war_router)
    dp.include_router(rp_router)
    dp.include_router(marry_router)

    # =========================
    # ===== Донат =====
    # =========================
    # Здесь можно добавить роутеры по донату, если они есть
    # dp.include_router(donate_router)
    # dp.include_router(shop_donate_router)

    # =========================
    # ===== Топы / Рейтинги =====
    # =========================
    dp.include_router(top_router)

    # =========================
    # ===== Общий чат (последний) =====
    # =========================
    dp.include_router(chat_router)
