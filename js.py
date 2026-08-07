import asyncio
import logging
import sys
import os
import sqlite3
import json
import time
import random
import string
import re
import html as html_lib
import urllib.parse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from typing import Dict, Optional, List, Any, Tuple, Callable

import requests
from bs4 import BeautifulSoup
from aiogram import Bot, Dispatcher, F
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.types import (
    Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton,
    BufferedInputFile, FSInputFile, InputMediaDocument, InputMediaPhoto
)
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.dispatcher.event.bases import SkipHandler
from colorama import init

init(autoreset=True)
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

promo_users = {}
user_results_cache = {}
user_current_page = {}
user_ui_messages = {}
user_report_messages = {}

BOT_TOKEN = "8991773334:AAGTXVN5oEd-kr7_BGNZxQWl8K4hMclzoHE"
ADMIN_IDS = [8557521484, 7757856152]
REQUIRED_CHANNEL_ID = -1003970730388
REQUIRED_CHANNEL_LINK = "https://t.me/+_RhKK7tXulU4OWYy"
REQUIRE_SUBSCRIPTION = True

JITLER_KEYS = ["2dnIR65njDpE06LEEt6vp3ne","JPl3E4Ng68hyIyWnojUL8XxF","OOm8kHwpAAzqOnxqCVGMnUze","kUULzKkHsZCqsKZyHEGi2z2M","YHT9bpgpNCEv88unmUYKmoNl"]
NIGHTSEARCH_API_KEY = "sk_66beac29ce86f915b184a9ddde7aecbfc6177ab265cf5c1f579ce53219422234"
LEAKCHECK_API_KEY = "49535f49545f5245414c4c595f4150495f4b4559"
TRUECALLER_INSTALLATION_ID = "a1i2N--Ql8rEHHVAS8AVeQ"
DEPSEARCH_TOKEN = "OsMTcjyHTRtfABnWA4V3d12SYKVIYE8z"
TELEGRAM_CHARACTERISTICS_TOKEN = "142:8f4YSA_JwP336VNXZ2WwI1fG95NSeFzd"
TELEGRAM_CHARACTERISTICS_URL = "https://kartoshka.free/v1"
FRANCECORE_URL = "https://francecore.vercel.app/api/search"
INFINITY_TOKEN = "Bjm928HUcvsw923ZMBX19gd110FWSZgd"
INFINITY_URL = "https://infinity-search.fun/find.php"
VK_TOKEN = "0af157510af157510af15751aa0a89e69600af10af157516a0bc15996e74fe2b440998c"
VK_API_VERSION = "5.199"
DAILY_LIMIT = 3
SUBSCRIPTION_PRICES = {"1day":{"price":25,"label":"1 день","days":1},"1week":{"price":100,"label":"1 неделя","days":7},"1month":{"price":175,"label":"1 месяц","days":30},"unlimited":{"price":300,"label":"Бесконечная","days":9999}}
PAYMENT_CONTACTS = ["@ipraf","@thremorr"]
DATABASE_PATH = "data/fish_osint.db"
BANNER_PATH = "/storage/emulated/0/Download/AyuGram/Telegram/IMG_20260723_080327_334.jpg"
DEEPSCAN_KEYS = ["deepscan_8900730363:8REhy4bY","deepscan_572562339:ejLjxG7q"]
ONUX_API_KEY = "On-5uWjrSNOtWFRjqTm"

class Database:
    def __init__(self, db_path):
        self.db_path = db_path
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        self.init_db()
    def init_db(self):
        with sqlite3.connect(self.db_path) as conn:
            c = conn.cursor()
            c.execute("CREATE TABLE IF NOT EXISTS users (user_id INTEGER PRIMARY KEY, username TEXT, first_name TEXT, balance INTEGER DEFAULT 0, premium_balance INTEGER DEFAULT 0, subscription_type TEXT DEFAULT 'none', subscription_until TIMESTAMP, is_admin INTEGER DEFAULT 0, is_banned INTEGER DEFAULT 0, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)")
            c.execute("CREATE TABLE IF NOT EXISTS daily_usage (user_id INTEGER, date TEXT, count INTEGER DEFAULT 0, PRIMARY KEY (user_id, date))")
            c.execute("CREATE TABLE IF NOT EXISTS promo_codes (id INTEGER PRIMARY KEY AUTOINCREMENT, code TEXT UNIQUE NOT NULL, reward_type TEXT, reward_value INTEGER DEFAULT 0, reward_label TEXT, max_activations INTEGER DEFAULT 1, used_count INTEGER DEFAULT 0, expires_at TIMESTAMP, created_by INTEGER, is_active INTEGER DEFAULT 1, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)")
            try: c.execute("ALTER TABLE promo_codes ADD COLUMN created_at TIMESTAMP")
            except: pass
            c.execute("CREATE TABLE IF NOT EXISTS used_promocodes (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, promo_id INTEGER, used_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP, FOREIGN KEY(user_id) REFERENCES users(user_id), FOREIGN KEY(promo_id) REFERENCES promo_codes(id))")
            c.execute("CREATE TABLE IF NOT EXISTS search_history (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, search_type TEXT, query TEXT, result TEXT, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)")
            conn.commit()
    def get_user(self, user_id):
        try:
            with sqlite3.connect(self.db_path) as conn:
                c = conn.cursor()
                c.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
                return c.fetchone()
        except: return None
    def create_user(self, user_id, username, first_name):
        try:
            with sqlite3.connect(self.db_path) as conn:
                c = conn.cursor()
                c.execute("INSERT INTO users (user_id, username, first_name, balance, premium_balance) VALUES (?, ?, ?, 3, 0)", (user_id, username, first_name))
                conn.commit()
                self.reset_daily_limit(user_id)
                return True
        except: return False
    def reset_daily_limit(self, user_id):
        try:
            today = datetime.now().strftime("%Y-%m-%d")
            with sqlite3.connect(self.db_path) as conn:
                c = conn.cursor()
                c.execute("INSERT OR REPLACE INTO daily_usage (user_id, date, count) VALUES (?, ?, 0)", (user_id, today))
                conn.commit()
        except: pass
    def get_daily_usage(self, user_id):
        try:
            today = datetime.now().strftime("%Y-%m-%d")
            with sqlite3.connect(self.db_path) as conn:
                c = conn.cursor()
                c.execute("SELECT count FROM daily_usage WHERE user_id = ? AND date = ?", (user_id, today))
                r = c.fetchone()
                if r: return r[0]
                self.reset_daily_limit(user_id)
                return 0
        except: return 0
    def increment_daily_usage(self, user_id):
        try:
            today = datetime.now().strftime("%Y-%m-%d")
            with sqlite3.connect(self.db_path) as conn:
                c = conn.cursor()
                c.execute("INSERT OR REPLACE INTO daily_usage (user_id, date, count) VALUES (?, ?, COALESCE((SELECT count FROM daily_usage WHERE user_id = ? AND date = ?), 0) + 1)", (user_id, today, user_id, today))
                conn.commit()
                return True
        except: return False
    def update_balance(self, user_id, amount, is_premium=False):
        try:
            col = "premium_balance" if is_premium else "balance"
            with sqlite3.connect(self.db_path) as conn:
                c = conn.cursor()
                c.execute(f"SELECT {col} FROM users WHERE user_id = ?", (user_id,))
                cur = c.fetchone()
                if not cur: return False
                nv = int(cur[0] or 0) + int(amount)
                if nv < 0: return False
                c.execute(f"UPDATE users SET {col} = ? WHERE user_id = ?", (nv, user_id))
                conn.commit()
                return True
        except: return False
    def consume_balance(self, user_id, is_premium=False):
        try:
            col = "premium_balance" if is_premium else "balance"
            with sqlite3.connect(self.db_path) as conn:
                c = conn.cursor()
                c.execute(f"UPDATE users SET {col} = {col} - 1 WHERE user_id = ? AND {col} > 0", (user_id,))
                conn.commit()
                return c.rowcount == 1
        except: return False
    def get_balances(self, user_id):
        try:
            u = self.get_user(user_id)
            if not u: return 0, 0
            return u[3], u[4]
        except: return 0, 0
    def update_subscription(self, user_id, sub_type, days):
        try:
            if days <= 0: return False
            with sqlite3.connect(self.db_path) as conn:
                c = conn.cursor()
                c.execute("SELECT subscription_until FROM users WHERE user_id = ?", (user_id,))
                row = c.fetchone()
                if not row: return False
                starts = datetime.now()
                if row[0]:
                    try:
                        cu = datetime.strptime(row[0], "%Y-%m-%d %H:%M:%S")
                        if cu > starts: starts = cu
                    except: pass
                until = (starts + timedelta(days=days)).strftime("%Y-%m-%d %H:%M:%S")
                c.execute("UPDATE users SET subscription_type = ?, subscription_until = ? WHERE user_id = ?", (sub_type, until, user_id))
                conn.commit()
                return c.rowcount == 1
        except: return False
    def get_subscription_status(self, user_id):
        try:
            u = self.get_user(user_id)
            if not u: return "none", None
            st = u[5]
            until_str = u[6]
            if not st or st == "none": return "none", None
            if until_str:
                try:
                    until = datetime.strptime(until_str, "%Y-%m-%d %H:%M:%S")
                    if until > datetime.now(): return st, until
                except: pass
            return "expired", None
        except: return "none", None
    def set_admin(self, user_id, is_admin):
        try:
            with sqlite3.connect(self.db_path) as conn:
                c = conn.cursor()
                c.execute("UPDATE users SET is_admin = ? WHERE user_id = ?", (is_admin, user_id))
                conn.commit()
                return True
        except: return False
    def set_banned(self, user_id, is_banned):
        try:
            with sqlite3.connect(self.db_path) as conn:
                c = conn.cursor()
                c.execute("UPDATE users SET is_banned = ? WHERE user_id = ?", (is_banned, user_id))
                conn.commit()
                return True
        except: return False
    def get_all_users(self):
        try:
            with sqlite3.connect(self.db_path) as conn:
                c = conn.cursor()
                c.execute("SELECT user_id, username, first_name, balance, premium_balance, subscription_type, subscription_until, is_admin, is_banned, created_at FROM users")
                return c.fetchall()
        except: return []
    def get_search_stats(self):
        try:
            with sqlite3.connect(self.db_path) as conn:
                c = conn.cursor()
                c.execute("SELECT COUNT(*) FROM search_history")
                total = c.fetchone()[0]
                c.execute("SELECT COUNT(DISTINCT user_id) FROM search_history")
                users = c.fetchone()[0]
                return total, users
        except: return 0, 0
    def save_search_history(self, user_id, search_type, query, result):
        try:
            with sqlite3.connect(self.db_path) as conn:
                c = conn.cursor()
                c.execute("INSERT INTO search_history (user_id, search_type, query, result) VALUES (?, ?, ?, ?)", (user_id, search_type, query, result))
                conn.commit()
                return True
        except: return False
    def create_promo(self, code, reward_type, reward_value, reward_label, max_activations=1):
        try:
            with sqlite3.connect(self.db_path) as conn:
                c = conn.cursor()
                expires = (datetime.now() + timedelta(days=7)).strftime("%Y-%m-%d %H:%M:%S")
                c.execute("INSERT INTO promo_codes (code, reward_type, reward_value, reward_label, max_activations, expires_at, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)", (code.upper(), reward_type, reward_value, reward_label, max_activations, expires, datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
                conn.commit()
                return True
        except: return False
    def use_promo(self, code, user_id):
        try:
            with sqlite3.connect(self.db_path) as conn:
                c = conn.cursor()
                c.execute("SELECT * FROM promo_codes WHERE upper(code) = ? AND is_active = 1", (code.upper(),))
                promo = c.fetchone()
                if not promo: return None, "❌ Промокод не найден"
                expires = datetime.strptime(promo[7], "%Y-%m-%d %H:%M:%S")
                if expires < datetime.now(): return None, "❌ Срок действия промокода истёк"
                if promo[6] >= promo[5]: return None, "❌ Промокод больше не активен"
                c.execute("SELECT * FROM used_promocodes WHERE user_id = ? AND promo_id = ?", (user_id, promo[0]))
                if c.fetchone(): return None, "❌ Вы уже использовали этот промокод"
                c.execute("INSERT INTO used_promocodes (user_id, promo_id) VALUES (?, ?)", (user_id, promo[0]))
                c.execute("UPDATE promo_codes SET used_count = used_count + 1 WHERE id = ?", (promo[0],))
                conn.commit()
                return promo, None
        except: return None, "❌ Ошибка базы данных"
    def get_all_promos(self):
        try:
            with sqlite3.connect(self.db_path) as conn:
                c = conn.cursor()
                c.execute("SELECT * FROM promo_codes ORDER BY created_at DESC")
                return c.fetchall()
        except: return []

db = Database(DATABASE_PATH)

class MultiJitler:
    def __init__(self, keys):
        self.keys = keys
    def search(self, search_type, query):
        for key in self.keys:
            try:
                r = requests.post("https://api.jitler.top/search", headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"}, json={"type": search_type, "query": query}, timeout=30)
                if r.status_code == 200:
                    data = r.json()
                    if "response" in data: return data
            except: continue
        return {"error": "Все ключи Jitler не работают"}
    def search_phone(self, phone):
        clean = re.sub(r"\D", "", phone)
        if not clean: return {"error": "Пустой номер телефона"}
        result = self.search("number", clean)
        payload = result.get("response") if isinstance(result, dict) else None
        if not result.get("error") and payload not in (None, "", [], {}) and not (isinstance(payload, dict) and (payload.get("error") or payload.get("success") is False)):
            return result
        return self.search("phone", clean)
    @staticmethod
    def get_results_list(result):
        if not isinstance(result, dict) or result.get("error"): return []
        payload = result.get("response")
        if payload in (None, "", [], {}): return []
        candidates = payload if isinstance(payload, list) else [payload]
        normalized = []
        for item in candidates:
            if isinstance(item, dict): normalized.append(item)
            elif item not in (None, ""): normalized.append({"result": item})
        return normalized

class VKOSINTTool:
    def __init__(self):
        self.vk_token = VK_TOKEN
        self.vk_version = VK_API_VERSION
        self.base_url = "https://api.vk.com/method/"
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"})
        self.jitler = MultiJitler(JITLER_KEYS)
    def _request(self, method, params):
        params = {**params, "access_token": self.vk_token, "v": self.vk_version}
        try:
            r = self.session.get(f"{self.base_url}{method}", params=params, timeout=10)
            r.raise_for_status()
            data = r.json()
            if "error" in data: return {"error": data["error"].get("error_msg", "Unknown error")}
            return data.get("response", {})
        except Exception as e: return {"error": str(e)}
    def _extract_vk_id(self, vk_id):
        vk_id = str(vk_id).strip()
        id_match = re.search(r'(?:^|\b)id[\s:_-]*(\d+)', vk_id, re.I)
        if id_match: return id_match.group(1)
        if "vk.com/" in vk_id or "vk.ru/" in vk_id:
            m = re.search(r'vk\.(?:com|ru)/(?:id)?(\d+)', vk_id, re.I)
            if m: return m.group(1)
            m = re.search(r'vk\.(?:com|ru)/([a-zA-Z0-9_\.]+)', vk_id, re.I)
            if m: return m.group(1)
        if vk_id.isdigit(): return vk_id
        return vk_id
    def _format_date(self, ts):
        try: return datetime.fromtimestamp(int(ts)).strftime("%d.%m.%Y %H:%M")
        except: return str(ts)
    def _clean_text(self, text, max_len=500):
        if not text: return ""
        text = re.sub(r'\s+', ' ', text).strip()
        if len(text) > max_len: return text[:max_len] + "..."
        return text
    def _extract_phones_from_text(self, text):
        phones = []
        if not text: return phones
        patterns = [r'\+?7\d{10}', r'8\d{10}', r'\+?\d{1,3}[\s\-]?\(?\d{3}\)?[\s\-]?\d{3}[\s\-]?\d{2}[\s\-]?\d{2}', r'\d{3}[\s\-]?\d{3}[\s\-]?\d{2}[\s\-]?\d{2}', r'\(?\d{3}\)?[\s\-]?\d{3}[\s\-]?\d{2}[\s\-]?\d{2}']
        for p in patterns:
            matches = re.findall(p, text)
            for m in matches:
                clean = re.sub(r'[\s\-\(\)]', '', m)
                if len(clean) >= 10:
                    if clean.startswith('8') and len(clean) == 11: clean = '7' + clean[1:]
                    if not clean.startswith('+') and len(clean) == 11: clean = '+' + clean
                    if clean not in phones: phones.append(clean)
        return phones[:10]
    def _get_photos(self, vk_id, album_id="profile", count=10):
        try:
            photos = self._request("photos.get", {"owner_id": vk_id, "album_id": album_id, "count": count, "extended": 1, "photo_sizes": 1})
            if photos and not photos.get("error"):
                items = []
                for photo in photos.get("items", [])[:count]:
                    sizes = photo.get("sizes", [])
                    largest = max(sizes, key=lambda s: s.get("width", 0) * s.get("height", 0), default={})
                    if largest:
                        items.append({"id": photo.get("id"), "url": largest.get("url", ""), "width": largest.get("width", 0), "height": largest.get("height", 0), "likes": photo.get("likes", {}).get("count", 0), "comments": photo.get("comments", {}).get("count", 0), "date": self._format_date(photo.get("date")), "text": self._clean_text(photo.get("text", ""), 200)})
                return items
            return []
        except: return []
    def _get_user_photo(self, vk_id):
        try:
            user = self._request("users.get", {"user_ids": vk_id, "fields": "photo_max,photo_200,photo_100"})
            if user and not (isinstance(user, dict) and user.get("error")):
                ud = user[0] if isinstance(user, list) and len(user) > 0 else user
                if isinstance(ud, dict): return ud.get("photo_max") or ud.get("photo_200") or ud.get("photo_100")
            return None
        except: return None
    def _search_by_jitler(self, vk_id):
        try:
            result = self.jitler.search("vk", vk_id)
            if result and "response" in result: return result["response"]
            return {}
        except: return {}
    def _search_phones_in_comments(self, vk_id):
        phones = []
        try:
            wall = self._request("wall.get", {"owner_id": vk_id, "count": 10, "extended": 1})
            if wall and not wall.get("error"):
                for post in wall.get("items", [])[:5]:
                    phones.extend(self._extract_phones_from_text(post.get("text", "")))
                    comments = self._request("wall.getComments", {"owner_id": vk_id, "post_id": post.get("id"), "count": 20, "need_likes": 1, "extended": 1})
                    if comments and not comments.get("error"):
                        for comment in comments.get("items", []):
                            phones.extend(self._extract_phones_from_text(comment.get("text", "")))
                            if comment.get("thread", {}).get("count", 0) > 0:
                                thread = self._request("wall.getComments", {"owner_id": vk_id, "post_id": post.get("id"), "comment_id": comment.get("id"), "count": 10})
                                if thread and not thread.get("error"):
                                    for reply in thread.get("items", []):
                                        phones.extend(self._extract_phones_from_text(reply.get("text", "")))
        except: pass
        unique = []
        for p in phones:
            if p not in unique: unique.append(p)
        return unique[:10]
    def _external_topdb(self, vk_id):
        url = f"http://topdb.ru/id{vk_id}"
        try:
            r = requests.get(url, headers=self.session.headers, timeout=15)
            r.raise_for_status()
            text = BeautifulSoup(r.content, "html.parser").get_text("\n", strip=True)
            if "Пользователь не найден" in text: return {"source": "TopDB", "url": url, "info": "Информация не найдена"}
            start = -1
            for m in ("Полезное", "Личная информация", "Основное", "Интересы"):
                start = text.find(m)
                if start != -1: break
            if start == -1: info = text[:1500]
            else:
                end = text.find("Контакты", start)
                info = text[start:end if end != -1 else None]
            return {"source": "TopDB", "url": url, "info": self._clean_text(info, 1500)}
        except Exception as e: return {"source": "TopDB", "url": url, "error": str(e)}
    def _external_poiski_pro(self, vk_id):
        url = f"https://poiski.pro/vk/user/id{vk_id}"
        try:
            r = requests.get(url, headers=self.session.headers, timeout=15)
            r.raise_for_status()
            soup = BeautifulSoup(r.text, "html.parser")
            for tag in soup(["script", "style"]): tag.decompose()
            lines = [line.strip() for line in soup.get_text("\n").splitlines() if len(line.strip()) > 3]
            for i, line in enumerate(lines):
                if "Адрес страницы" in line:
                    lines = lines[:i]
                    break
            return {"source": "Poiski.pro", "url": url, "info": self._clean_text("\n".join(lines), 1500) or "Информация не найдена"}
        except Exception as e: return {"source": "Poiski.pro", "url": url, "error": str(e)}
    def _external_onli_vk(self, vk_id):
        url = f"https://onli-vk.ru/id{vk_id}"
        try:
            r = requests.get(url, headers=self.session.headers, timeout=15)
            r.raise_for_status()
            text = BeautifulSoup(r.text, "html.parser").get_text("\n")
            patterns = (r"Online[^.]*", r"Онлайн[^.]*", r"Offline[^.]*?последняя активность[^.]*", r"Оффлайн[^.]*?последняя активность[^.]*", r"был.*в сети[^.]*", r"была.*в сети[^.]*", r"активность.*\d{1,2}\s+\w+\s+\d{4}")
            for line in text.splitlines():
                clean = " ".join(line.split())
                if len(clean) < 5: continue
                for p in patterns:
                    m = re.search(p, clean, re.I)
                    if m: return {"source": "Onli VK", "url": url, "activity": " ".join(m.group(0).split())}
            return {"source": "Onli VK", "url": url, "activity": "Информация не найдена"}
        except Exception as e: return {"source": "Onli VK", "url": url, "error": str(e)}
    def _external_looka_one(self, vk_id):
        url = f"https://looka.one/vk_user/id{vk_id}"
        try:
            r = requests.get(url, headers=self.session.headers, timeout=15)
            r.raise_for_status()
            soup = BeautifulSoup(r.text, "html.parser")
            content = soup.find("div", class_="profile-info") or soup.find("main") or soup.find("article")
            if not content: raise ValueError("Информация не найдена")
            info = content.get_text(" ", strip=True)
            for phrase in ("Ориентировочное положение на карте", "Эта страница создана на лету", "путем запроса к API от ВКонтакте", "содержащего только открытые данные", "Сайт Looka.one НЕ собирает и НЕ хранит данные", "Политика персональных данных", "Удаление информации"):
                info = info.replace(phrase, "")
            info = self._clean_text(info, 1500)
            if not info: raise ValueError("Информация не найдена")
            return {"source": "Looka.one", "url": url, "info": info}
        except Exception as e: return {"source": "Looka.one", "url": url, "error": str(e)}
    def search(self, vk_id):
        vk_id = self._extract_vk_id(vk_id)
        result = {"query": vk_id, "modules": {}, "photos": [], "phones": []}
        profile_photo = self._get_user_photo(vk_id)
        if profile_photo: result["profile_photo"] = profile_photo
        photos = self._get_photos(vk_id, "profile", 10)
        if photos: result["photos"] = photos
        jitler_data = self._search_by_jitler(vk_id)
        if jitler_data: result["jitler_data"] = jitler_data
        phones = self._search_phones_in_comments(vk_id)
        if phones: result["phones"] = phones
        try:
            user = self._request("users.get", {"user_ids": vk_id, "fields": "photo_max,verified,sex,bdate,city,country,home_town,status,education,about,activities,interests,music,movies,tv,books,games,quotes,online,last_seen,followers_count,occupation,relation,personal,schools,universities"})
            if user and not (isinstance(user, dict) and user.get("error")):
                ud = user[0] if isinstance(user, list) and len(user) > 0 else user
                if isinstance(ud, dict):
                    result["modules"]["user_info"] = {"success": True, "data": {"id": ud.get("id"), "first_name": ud.get("first_name", ""), "last_name": ud.get("last_name", ""), "domain": ud.get("domain", ""), "sex": "Женский" if ud.get("sex") == 1 else "Мужской" if ud.get("sex") == 2 else "Не указан", "bdate": ud.get("bdate", "Не указана"), "city": ud.get("city", {}).get("title", "Не указан"), "country": ud.get("country", {}).get("title", "Не указана"), "home_town": ud.get("home_town", "Не указан"), "status": ud.get("status", "Нет статуса"), "about": ud.get("about", ""), "activities": ud.get("activities", ""), "interests": ud.get("interests", ""), "music": ud.get("music", ""), "movies": ud.get("movies", ""), "tv": ud.get("tv", ""), "books": ud.get("books", ""), "games": ud.get("games", ""), "quotes": ud.get("quotes", ""), "verified": ud.get("verified", 0) == 1, "photo": ud.get("photo_max", ""), "online": ud.get("online", 0) == 1, "followers_count": ud.get("followers_count", 0), "last_seen": self._format_date(ud.get("last_seen", {}).get("time", 0)) if ud.get("last_seen") else "Неизвестно"}}
                    if ud.get("id"): vk_id = str(ud["id"])
        except Exception as e: result["modules"]["user_info"] = {"success": False, "error": str(e)}
        try:
            groups = self._request("groups.get", {"user_id": vk_id, "extended": 1, "fields": "name,members_count,photo_200", "count": 50})
            if groups and not groups.get("error"):
                items = groups.get("items", [])
                result["modules"]["groups"] = {"success": True, "data": {"count": groups.get("count", 0), "groups": [{"id": g.get("id"), "name": g.get("name", "Без названия"), "members_count": g.get("members_count", 0), "photo": g.get("photo_200", "")} for g in items[:20]]}}
        except Exception as e: result["modules"]["groups"] = {"success": False, "error": str(e)}
        try:
            wall = self._request("wall.get", {"owner_id": vk_id, "count": 20, "extended": 1})
            if wall and not wall.get("error"):
                posts = wall.get("items", [])
                prepared = []
                for post in posts[:10]:
                    post_photos = []
                    for att in post.get("attachments", []):
                        if att.get("type") == "photo":
                            photo = att.get("photo", {})
                            sizes = photo.get("sizes", [])
                            largest = max(sizes, key=lambda s: s.get("width", 0) * s.get("height", 0), default={})
                            if largest: post_photos.append(largest.get("url", ""))
                    pi = {"id": post.get("id"), "date": self._format_date(post.get("date")), "text": self._clean_text(post.get("text", ""), 300), "likes": post.get("likes", {}).get("count", 0), "reposts": post.get("reposts", {}).get("count", 0), "views": post.get("views", {}).get("count", 0), "comments_count": post.get("comments", {}).get("count", 0), "link": f"https://vk.com/wall{vk_id}_{post.get('id')}", "photos": post_photos[:5], "comments": []}
                    if pi["comments_count"] and len(prepared) < 5:
                        comments = self._request("wall.getComments", {"owner_id": vk_id, "post_id": post.get("id"), "count": 10, "need_likes": 1, "extended": 1})
                        if isinstance(comments, dict) and not comments.get("error"):
                            pi["comments"] = [{"id": c.get("id"), "date": self._format_date(c.get("date")), "text": self._clean_text(c.get("text", ""), 200), "likes": c.get("likes", {}).get("count", 0)} for c in comments.get("items", []) if not c.get("deleted")]
                    prepared.append(pi)
                result["modules"]["wall"] = {"success": True, "data": {"count": len(posts), "posts": prepared}}
        except Exception as e: result["modules"]["wall"] = {"success": False, "error": str(e)}
        try:
            friends = self._request("friends.get", {"user_id": vk_id, "count": 20, "fields": "online,photo_100"})
            if friends and not friends.get("error"):
                items = friends.get("items", [])
                result["modules"]["friends"] = {"success": True, "data": {"count": friends.get("count", 0), "friends": [{"id": f.get("id"), "first_name": f.get("first_name", ""), "last_name": f.get("last_name", ""), "online": f.get("online", 0) == 1, "photo": f.get("photo_100", "")} for f in items[:10]]}}
        except Exception as e: result["modules"]["friends"] = {"success": False, "error": str(e)}
        try:
            subs = self._request("users.getSubscriptions", {"user_id": vk_id, "count": 20, "extended": 1})
            if subs and not subs.get("error"):
                items = subs.get("items", [])
                result["modules"]["subscriptions"] = {"success": True, "data": {"count": subs.get("count", len(items)), "subscriptions": [{"id": item.get("id"), "name": item.get("name", "Без названия")} for item in items[:20]]}}
        except Exception as e: result["modules"]["subscriptions"] = {"success": False, "error": str(e)}
        for name, func in {"topdb": self._external_topdb, "poiski_pro": self._external_poiski_pro, "onli_vk": self._external_onli_vk, "looka_one": self._external_looka_one}.items():
            try:
                data = func(vk_id)
                result["modules"][name] = {"success": True, "data": data}
            except Exception as e: result["modules"][name] = {"success": False, "error": str(e)}
        return result
    def format_result(self, result):
        if not result: return "❌ Данные не найдены"
        lines = ["🔗 VK OSINT РЕЗУЛЬТАТЫ", ""]
        if result.get("profile_photo"):
            lines.append("🖼 ФОТО ПРОФИЛЯ:")
            lines.append(f"├ {result['profile_photo']}")
            lines.append("")
        phones = result.get("phones", [])
        if phones:
            lines.append("📞 НАЙДЕННЫЕ НОМЕРА ТЕЛЕФОНОВ:")
            for p in phones[:5]: lines.append(f"├ {p}")
            if len(phones) > 5: lines.append(f"└ ... и ещё {len(phones) - 5} номеров")
            lines.append("")
        ui = result.get("modules", {}).get("user_info", {})
        if ui.get("success"):
            d = ui.get("data", {})
            lines.append("👤 ОСНОВНАЯ ИНФОРМАЦИЯ")
            lines.append(f"├ ФИО: {d.get('first_name', '')} {d.get('last_name', '')}")
            lines.append(f"├ ID: {d.get('id', '')}")
            lines.append(f"├ Пол: {d.get('sex', 'Не указан')}")
            lines.append(f"├ ДР: {d.get('bdate', 'Не указана')}")
            lines.append(f"├ Город: {d.get('city', 'Не указан')}")
            lines.append(f"├ Онлайн: {'🟢 Да' if d.get('online') else '⚪ Нет'}")
            if d.get('about'): lines.append(f"├ О себе: {d.get('about', '')[:200]}")
            lines.append("")
        jd = result.get("jitler_data", {})
        if jd:
            lines.append("🔍 ДАННЫЕ ИЗ JITLER:")
            if isinstance(jd, dict):
                for k, v in jd.items():
                    if v and str(v).strip(): lines.append(f"├ {k}: {v}")
            elif isinstance(jd, list):
                for item in jd[:5]:
                    if isinstance(item, dict):
                        for k, v in item.items():
                            if v and str(v).strip(): lines.append(f"├ {k}: {v}")
            lines.append("")
        photos = result.get("photos", [])
        if photos:
            lines.append(f"📸 ФОТОГРАФИИ ({len(photos)})")
            for p in photos[:5]:
                lines.append(f"├ 🖼 {p.get('url', '')}")
                if p.get('text'): lines.append(f"│  📝 {p.get('text', '')[:100]}")
                lines.append(f"│  👍 {p.get('likes', 0)} 💬 {p.get('comments', 0)}")
            if len(photos) > 5: lines.append(f"└ ... и ещё {len(photos) - 5} фото")
            lines.append("")
        groups = result.get("modules", {}).get("groups", {})
        if groups.get("success"):
            d = groups.get("data", {})
            lines.append(f"📚 ГРУППЫ ({d.get('count', 0)})")
            for g in d.get("groups", [])[:10]: lines.append(f"├ {g.get('name', 'Без названия')} (участников: {g.get('members_count', 0)})")
            lines.append("")
        wall = result.get("modules", {}).get("wall", {})
        if wall.get("success"):
            d = wall.get("data", {})
            lines.append(f"📝 ПОСТЫ ({d.get('count', 0)})")
            for p in d.get("posts", [])[:5]:
                t = p.get('text', '')[:100]
                if t: lines.append(f"├ {t}...")
                if p.get('photos'): lines.append(f"│  📸 {len(p['photos'])} фото")
                lines.append(f"│  👍 {p.get('likes', 0)} 💬 {p.get('comments_count', 0)} 🔁 {p.get('reposts', 0)}")
            lines.append("")
        friends = result.get("modules", {}).get("friends", {})
        if friends.get("success"):
            d = friends.get("data", {})
            lines.append(f"👥 ДРУЗЬЯ ({d.get('count', 0)})")
            for f in d.get("friends", [])[:10]:
                status = "🟢" if f.get('online') else "⚪"
                lines.append(f"├ {status} {f.get('first_name', '')} {f.get('last_name', '')}")
            lines.append("")
        return "\n".join(lines) if len(lines) > 2 else "❌ Данные не найдены"
    def get_results_list(self, result):
        labels = {"user_info": "профиль", "groups": "группы", "wall": "посты и комментарии", "friends": "друзья", "subscriptions": "подписки", "photos": "фотографии", "topdb": "TopDB", "poiski_pro": "Poiski.pro", "onli_vk": "Onli VK", "looka_one": "Looka.one"}
        records = []
        if result.get("profile_photo"): records.append({"source": "📸 Фото профиля", "data": {"photo": result["profile_photo"]}})
        phones = result.get("phones", [])
        if phones: records.append({"source": "📞 Найденные номера", "data": {"phones": ", ".join(phones[:10])}})
        jd = result.get("jitler_data", {})
        if jd: records.append({"source": "🔍 Jitler", "data": jd if isinstance(jd, dict) else {"result": jd}})
        if result.get("photos"):
            for photo in result["photos"][:10]: records.append({"source": "📸 Фотография", "data": photo})
        for name, module in result.get("modules", {}).items():
            if not isinstance(module, dict) or not module.get("success"): continue
            data = module.get("data")
            if data not in (None, "", [], {}):
                records.append({"source": f"🔗 VK OSINT — {labels.get(name, name)}", "data": data if isinstance(data, dict) else {"result": data}})
        return records

class InfinityClient:
    def __init__(self, token=INFINITY_TOKEN):
        self.token = token
        self.base_url = INFINITY_URL
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": "FISH-OSINT/1.0"})
    def _clean_phone(self, phone):
        digits = ''.join(filter(str.isdigit, phone))
        if digits.startswith('8') and len(digits) == 11: return '7' + digits[1:]
        elif digits.startswith('9') and len(digits) == 10: return '7' + digits
        elif digits.startswith('7') and len(digits) == 11: return digits
        return digits
    def search(self, query, search_type="auto"):
        params = {"token": self.token}
        query = query.strip()
        if search_type == "auto":
            if "@" in query and "." in query: search_type = "email"
            elif "vk.com" in query.lower() or (query.isdigit() and len(query) > 5): search_type = "vk"
            elif any(c.isdigit() for c in query): search_type = "phone"
            else: search_type = "fio"
        if search_type == "phone":
            clean = self._clean_phone(query)
            if clean: params["phone"] = clean
            else: return {"success": False, "error": "Неверный номер телефона"}
        elif search_type == "email": params["email"] = query
        elif search_type == "fio": params["fio"] = query
        elif search_type == "vk": params["fio"] = query
        elif search_type == "bdate": params["bdate"] = query
        else: return {"success": False, "error": f"Неизвестный тип поиска: {search_type}"}
        try:
            r = self.session.get(self.base_url, params=params, timeout=10)
            if r.status_code == 200:
                data = r.json()
                if "results" in data and data["results"]: return {"success": True, "results": data["results"]}
                return {"success": False, "error": "Данные не найдены"}
            return {"success": False, "error": f"HTTP {r.status_code}"}
        except Exception as e: return {"success": False, "error": str(e)}
    def get_results_list(self, response):
        results = []
        if not response.get("success"): return results
        for item in response.get("results", [])[:10]:
            if isinstance(item, dict):
                flat = {}
                for k, v in item.items():
                    if v and str(v).strip(): flat[k] = v
                if flat: results.append({"source": "🔍 Infinity Search", "data": flat})
        return results

class DepSearchClient:
    def __init__(self, api_token):
        self.api_token = api_token
        self.base_url = "https://api.depsearch.sbs"
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": "FISH-OSINT/1.0"})
    def _make_request(self, endpoint, params=None):
        try:
            if params:
                qs = "&".join([f"{k}={urllib.parse.quote(str(v))}" for k, v in params.items() if v])
                url = f"{self.base_url}{endpoint}?{qs}&token={self.api_token}"
            else: url = f"{self.base_url}{endpoint}?token={self.api_token}"
            r = self.session.get(url, timeout=30)
            if r.status_code == 200: return r.json()
            return {"error": f"HTTP {r.status_code}"}
        except Exception as e: return {"error": str(e)}
    def search_phone(self, phone): return self._make_request("/quest", {"quest": phone, "type": "phone"})
    def search_name(self, name): return self._make_request("/quest", {"quest": name, "type": "name"})
    def search_email(self, email): return self._make_request("/quest", {"quest": email, "type": "email"})
    def search_nick(self, nick): return self._make_request("/quest", {"quest": nick, "type": "nick"})
    def search_vk(self, vk_id): return self._make_request("/quest", {"quest": vk_id, "type": "vk"})
    def search_telegram(self, tg_id): return self._make_request("/quest", {"quest": tg_id, "type": "telegram"})
    def search_ip(self, ip): return self._make_request("/quest", {"quest": ip, "type": "ip"})
    def search_card(self, card): return self._make_request("/quest", {"quest": card, "type": "card"})
    def search_imei(self, imei): return self._make_request("/quest", {"quest": imei, "type": "imei"})
    def search_address(self, addr): return self._make_request("/quest", {"quest": addr, "type": "address"})
    def search_passport(self, pp): return self._make_request("/quest", {"quest": pp, "type": "passport"})
    def search_inn(self, inn): return self._make_request("/quest", {"quest": inn, "type": "inn"})
    def search_snils(self, snils): return self._make_request("/quest", {"quest": snils, "type": "snils"})
    def search_vin(self, vin): return self._make_request("/quest", {"quest": vin, "type": "vin"})
    def search_car_number(self, cn): return self._make_request("/quest", {"quest": cn, "type": "car_number"})
    def get_results_list(self, data):
        results = []
        if data.get("error"): return results
        if "results" in data and data["results"]:
            for item in data["results"][:10]:
                if isinstance(item, dict):
                    flat = {}
                    for k, v in item.items():
                        if v and str(v).strip():
                            if isinstance(v, list): flat[k] = ", ".join([str(x) for x in v[:3]])
                            else: flat[k] = v
                    if flat: results.append(flat)
        if "data" in data and data["data"]:
            di = data["data"]
            if isinstance(di, dict):
                flat = {}
                for k, v in di.items():
                    if v and str(v).strip():
                        if isinstance(v, list): flat[k] = ", ".join([str(x) for x in v[:3]])
                        else: flat[k] = v
                if flat: results.append(flat)
        return results[:10]

class NightSearchClient:
    def __init__(self, api_key):
        self.api_key = api_key
        self.url = "https://nightsearch.life/api/search"
        self.headers = {"X-API-Key": api_key, "Content-Type": "application/json; charset=utf-8"}
    def search(self, query, search_type="phone"):
        if search_type == "phone":
            query = re.sub(r'[^\d+]', '', query)
            if not query.startswith('+'): query = '+' + query
        try:
            r = requests.post(self.url, json={"query": query, "search_type": search_type}, headers=self.headers, timeout=30)
            return r.json()
        except Exception as e: return {"error": str(e)}
    def get_results_list(self, payload):
        if not isinstance(payload, dict) or payload.get("error"): return []
        candidates = []
        for key in ("results", "data", "response", "result"):
            v = payload.get(key)
            if isinstance(v, list): candidates.extend(v)
            elif isinstance(v, dict):
                nested = v.get("results") or v.get("data")
                if isinstance(nested, list): candidates.extend(nested)
                elif nested is not None: candidates.append(nested)
                else: candidates.append(v)
        if not candidates and payload.get("status") in ("success", True):
            record = {k: v for k, v in payload.items() if k not in {"status", "success", "message", "error"} and v not in (None, "", [], {})}
            if record: candidates.append(record)
        normalized = []
        for item in candidates[:10]:
            if isinstance(item, dict):
                data = {str(k): v for k, v in item.items() if v not in (None, "", [], {})}
                if data: normalized.append(data)
            elif item not in (None, ""): normalized.append({"result": item})
        return normalized

class FranceCoreClient:
    def __init__(self, base_url=FRANCECORE_URL):
        self.base_url = base_url
        self.headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36", "Referer": "https://francecore.vercel.app/", "Content-Type": "application/json", "Origin": "https://francecore.vercel.app"}
    @classmethod
    def clean_data(cls, value):
        if isinstance(value, dict):
            cleaned = {str(k): cls.clean_data(v) for k, v in value.items() if v not in (None, "", [], {})}
            return {k: v for k, v in cleaned.items() if v not in (None, "", [], {})}
        if isinstance(value, list):
            cleaned = [cls.clean_data(v) for v in value if v not in (None, "", [], {})]
            return [v for v in cleaned if v not in (None, "", [], {})]
        if isinstance(value, str): return value.strip()
        return value
    def search(self, query, search_type):
        if search_type not in {"phone", "telegram"}: return {"success": False, "error": "Неподдерживаемый тип FranceCore"}
        clean_query = query.strip()
        if search_type == "phone": clean_query = re.sub(r"[^\d+]", "", clean_query)
        else: clean_query = normalize_telegram_query(clean_query)
        if not clean_query: return {"success": False, "error": "Пустой запрос"}
        try:
            r = requests.post(self.base_url, headers=self.headers, json={"query": clean_query, "type": search_type}, timeout=20)
            r.raise_for_status()
            payload = self.clean_data(r.json())
            if payload in (None, "", [], {}): return {"success": False, "error": "Данные не найдены"}
            return {"success": True, "data": payload}
        except Exception as e: return {"success": False, "error": str(e)}
    def get_results_list(self, response):
        if not response.get("success"): return []
        payload = response.get("data")
        candidates = payload
        if isinstance(payload, dict):
            for key in ("results", "result", "data", "response", "items"):
                if payload.get(key) not in (None, "", [], {}):
                    candidates = payload[key]
                    break
        if not isinstance(candidates, list): candidates = [candidates]
        records = []
        for item in candidates[:10]:
            if isinstance(item, dict) and item: records.append(item)
            elif item not in (None, ""): records.append({"result": item})
        return records

class TruecallerAPI:
    def __init__(self):
        self.installation_id = TRUECALLER_INSTALLATION_ID
        self.session = requests.Session()
        self.session.headers.update({'User-Agent': 'Truecaller/11.2.6 (Android/8.0)', 'Accept': 'application/json'})
    def search(self, phone):
        clean = re.sub(r'[^\d+]', '', phone)
        if clean.startswith('8'): clean = '7' + clean[1:]
        if not clean.startswith('+'): clean = '+' + clean
        params = {'q': clean, 'countryCode': 'RU', 'type': '4', 'encoding': 'json', 'installationId': self.installation_id, 'platform': 'android', 'sdk': '1', 'stacktrace': 'false'}
        try:
            r = self.session.get("https://search5-noneu.truecaller.com/v2/search", params=params, timeout=15)
            if r.status_code == 200:
                data = r.json()
                if 'data' in data and data['data']:
                    rec = data['data'][0]
                    return {'success': True, 'name': rec.get('name'), 'phone': rec.get('phoneNumber'), 'country': rec.get('countryCode'), 'carrier': rec.get('carrier'), 'spam': rec.get('spam', False)}
            return {'success': False, 'error': f'HTTP {r.status_code}'}
        except Exception as e: return {'success': False, 'error': str(e)}

class LeakCheckClient:
    def __init__(self):
        self.api_url = "http://leakcheck.net/api/public"
        self.api_key = LEAKCHECK_API_KEY
    def search_phone(self, phone):
        try:
            r = requests.get(self.api_url, params={"key": self.api_key, "check": phone}, timeout=20)
            r.raise_for_status()
            data = r.json()
            sources = [{"name": s.get("name", "unknown"), "date": s.get("date", "unknown")} for s in data.get("sources", [])]
            return {"success": True, "phone": phone, "sources": sources}
        except Exception as e: return {"success": False, "error": str(e)}

class DeepScanClient:
    def __init__(self, api_keys):
        self.api_keys = api_keys
        self.base_url = "https://deepscan.cc/"
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": "FISH-OSINT/1.0"})
    def search(self, query, search_type="phone"):
        for key in self.api_keys:
            try:
                params = {"api_key": key, "query": query, "type": search_type}
                r = self.session.get(f"{self.base_url}api/search", params=params, timeout=30)
                if r.status_code == 200:
                    data = r.json()
                    if data.get("status") == "success":
                        return {"success": True, "data": data.get("data", {})}
            except Exception as e:
                logger.warning(f"DeepScan error with key {key}: {e}")
            continue
        return {"success": False, "error": "Все ключи DeepScan не работают"}

class OnuxClient:
    def __init__(self, api_key):
        self.api_key = api_key
        self.base_url = "https://onux.dev/api/"
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": "FISH-OSINT/1.0", "X-API-Key": api_key, "Content-Type": "application/json"})
    def search(self, query, search_type="phone"):
        try:
            payload = {"query": query.strip(), "search_type": search_type}
            r = self.session.post(f"{self.base_url}search", json=payload, timeout=60)
            if r.status_code == 200:
                data = r.json()
                if data.get("status") == "success" and data.get("results"): return {"success": True, "data": data}
                return {"success": False, "error": "Данные не найдены"}
            elif r.status_code == 401: return {"success": False, "error": "❌ Неверный API ключ Onux"}
            elif r.status_code == 403: return {"success": False, "error": "❌ Достигнут лимит запросов Onux"}
            elif r.status_code == 429: return {"success": False, "error": "❌ Превышен лимит запросов Onux"}
            else: return {"success": False, "error": f"HTTP {r.status_code}"}
        except Exception as e: return {"success": False, "error": str(e)}

class TelegramCharacteristicsClient:
    def __init__(self, token, base_url):
        self.base_url = base_url.rstrip("/")
        self.session = requests.Session()
        self.session.headers.update({"Authorization": f"Bearer {token}"})
    def _api_get(self, endpoint, params=None, retries=3):
        for attempt in range(retries):
            try:
                r = self.session.get(f"{self.base_url}{endpoint}", params=params, timeout=10)
                if r.status_code == 200:
                    payload = r.json()
                    if payload.get("ok"): return payload.get("result")
            except: pass
            if attempt < retries - 1: time.sleep(1 + attempt)
        return None
    def _search_owner(self, query):
        clean_query = query.strip()
        if clean_query.isdigit():
            for params in ({"telegramId": clean_query, "limit": 1}, {"q": clean_query, "limit": 5}, {"seeId": clean_query, "limit": 1}):
                result = self._api_get("/owners/search", params)
                items = result.get("items", []) if isinstance(result, dict) else []
                if params.get("q"):
                    exact = next((item for item in items if str(item.get("owner", {}).get("telegramId")) == clean_query), None)
                    if exact: return exact
                elif items: return items[0]
        username = clean_query.lstrip('@')
        result = self._api_get("/owners/search", {"q": username, "limit": 5})
        items = result.get("items", []) if isinstance(result, dict) else []
        exact = next((item for item in items if str(item.get("owner", {}).get("username", "")).lower() == username.lower()), None)
        if exact: return exact
        if len(clean_query) > 2:
            result = self._api_get("/owners/search", {"q": clean_query, "limit": 5})
            items = result.get("items", []) if isinstance(result, dict) else []
            if items: return items[0]
        return None
    def _get_history(self, ref, max_pages=3):
        history = []
        cursor = None
        for _ in range(max_pages):
            params = {"limit": 100}
            if cursor: params["cursor"] = cursor
            result = self._api_get(f"/owner/{ref}/history", params)
            if not isinstance(result, dict): break
            items = result.get("items", [])
            if not items: break
            history.extend(item for item in items if isinstance(item, dict))
            cursor = result.get("nextCursor")
            if not cursor: break
        return history
    @staticmethod
    def _person_label(person):
        if not isinstance(person, dict): return ""
        if person.get("username"): return f"@{person['username']}"
        if person.get("telegramId"): return str(person["telegramId"])
        return str(person.get("name") or "")
    def search(self, query):
        found = self._search_owner(query)
        if not found: return {"success": False, "error": "Пользователь Telegram не найден"}
        owner = found.get("owner", {})
        stats = found.get("stats", {})
        ref = owner.get("username") or owner.get("telegramId") or owner.get("seeId")
        if not ref: return {"success": False, "error": "У пользователя отсутствует идентификатор"}
        history = self._get_history(ref)
        owner_id = str(owner.get("telegramId") or "")
        hours, weekdays = Counter(), Counter()
        related = defaultdict(set)
        top_interactors = Counter()
        network_users, groups = set(), set()
        name_history = []
        for event in history:
            time_value = event.get("time", "")
            if time_value:
                try:
                    et = datetime.fromisoformat(str(time_value).replace("Z", "+00:00"))
                    hours[et.hour] += 1
                    weekdays[et.strftime("%A")] += 1
                except: pass
            if event.get("kind") != "GIFT":
                usernames = event.get("usernames", event.get("username", []))
                if isinstance(usernames, str): usernames = [usernames]
                formatted = [u if str(u).startswith("@") else f"@{u}" for u in usernames if u]
                if formatted: name_history.append({"date": str(time_value).split("T")[0], "usernames": formatted})
            if event.get("kind") == "GIFT":
                gift = event.get("giftAction", {})
                sender, receiver = gift.get("from", {}), gift.get("to", {})
                for relation, person in (("получал_от", sender), ("передавал_кому", receiver)):
                    person_id = str(person.get("telegramId") or "") if isinstance(person, dict) else ""
                    label = self._person_label(person)
                    if person_id and person_id != owner_id and label:
                        related[relation].add(label); network_users.add(label); top_interactors[label] += 1
            for field in ("from", "to", "user", "owner"):
                person = event.get(field)
                if isinstance(person, dict):
                    person_id = str(person.get("telegramId") or "")
                    label = self._person_label(person)
                    if person_id and person_id != owner_id and label: related["упоминается"].add(label)
            chat = event.get("chat")
            if isinstance(chat, dict) and chat.get("title"): groups.add(str(chat["title"]))
            for field in ("group", "channel", "chat_id"):
                val = event.get(field)
                if isinstance(val, str) and len(val) > 3: groups.add(val)
        total_actions = len(history)
        activity = {"total_events": total_actions}
        if hours:
            peak_hour, peak_count = hours.most_common(1)[0]
            activity.update({"peak_hour": f"{peak_hour}:00-{(peak_hour + 1) % 24}:00", "peak_events": peak_count, "morning_events": sum(hours[h] for h in range(6,12)), "day_events": sum(hours[h] for h in range(12,18)), "evening_events": sum(hours[h] for h in range(18,24)), "night_events": sum(hours[h] for h in range(0,6)), "top_weekdays": dict(weekdays.most_common(3))})
        followers = int(stats.get("followersCount", 0) or 0)
        following = int(stats.get("followingCount", 0) or 0)
        ratio = followers / following if following else float(followers > 0) * followers
        score = 25 if followers > 1000 else 20 if followers > 500 else 15 if followers > 100 else 10 if followers > 50 else 5 if followers > 10 else 0
        score += 20 if ratio > 10 else 15 if ratio > 5 else 10 if ratio > 2 else 5 if ratio > 1 else 0
        score += min(20, total_actions // 5)
        score += 5 if owner.get("name") else 0
        score += 10 if owner.get("username") else 0
        score += 15
        trust_level = "Высокий" if score >= 80 else "Средний" if score >= 60 else "Ниже среднего" if score >= 40 else "Низкий"
        unique_name_history = []
        seen = set()
        for item in sorted(name_history, key=lambda x: x.get("date", ""), reverse=True):
            marker = tuple(item["usernames"])
            if marker not in seen:
                seen.add(marker)
                unique_name_history.append(item)
            if len(unique_name_history) >= 10: break
        return {"success": True, "data": {"profile": {"username": f"@{owner['username']}" if owner.get("username") else "", "telegram_id": owner.get("telegramId"), "name": owner.get("name"), "see_id": owner.get("seeId"), "link": f"https://t.me/{owner['username']}" if owner.get("username") else ""}, "statistics": {"followers": followers, "following": following, "followers_to_following": round(ratio, 2)}, "username_history": unique_name_history, "activity": activity, "related_accounts": {k: sorted(v)[:20] for k, v in related.items() if v}, "network": {"total_interactions": sum(top_interactors.values()), "unique_contacts": len(network_users), "top_contacts": dict(top_interactors.most_common(10))}, "public_groups": sorted(groups)[:20], "trust": {"score": min(score, 100), "level": trust_level}}}
    def get_results_list(self, result):
        if not result.get("success"): return []
        labels = {"profile": "профиль", "statistics": "статистика", "username_history": "история имён", "activity": "активность", "related_accounts": "связанные аккаунты", "network": "сетевые связи", "public_groups": "публичные группы", "trust": "оценка доверия"}
        records = []
        for section, value in result.get("data", {}).items():
            if value in (None, "", [], {}): continue
            data = value if isinstance(value, dict) else {"items": value}
            records.append({"source": f"💬 Telegram — {labels.get(section, section)}", "data": data})
        return records

class VKParser:
    @staticmethod
    def parse_vk_id(value):
        value = value.strip().lower()
        m = re.search(r"id[\s:_-]*(\d+)", value)
        if m: return m.group(1)
        if value.isdigit(): return value
        return ""

infinity = InfinityClient()
jitler = MultiJitler(JITLER_KEYS)
depsearch = DepSearchClient(DEPSEARCH_TOKEN)
nightsearch = NightSearchClient(NIGHTSEARCH_API_KEY)
francecore = FranceCoreClient(FRANCECORE_URL)
telegram_characteristics = TelegramCharacteristicsClient(TELEGRAM_CHARACTERISTICS_TOKEN, TELEGRAM_CHARACTERISTICS_URL)
truecaller = TruecallerAPI()
leakcheck = LeakCheckClient()
deepscan = DeepScanClient(DEEPSCAN_KEYS)
onux = OnuxClient(ONUX_API_KEY)
vk_osint = VKOSINTTool()

storage = MemoryStorage()
bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=None))
dp = Dispatcher(storage=storage)

class SearchStates(StatesGroup):
    waiting_query = State()

class AdminStates(StatesGroup):
    waiting_admin_input = State()
    waiting_promo_type = State()
    waiting_promo_amount = State()
    waiting_promo_max_uses = State()
    waiting_promo_label = State()
    waiting_broadcast_text = State()
    waiting_promo_code_name = State()

async def check_subscription(user_id):
    if not REQUIRE_SUBSCRIPTION: return True
    try:
        cm = await bot.get_chat_member(chat_id=REQUIRED_CHANNEL_ID, user_id=user_id)
        return cm.status in ["member", "administrator", "creator"]
    except: return False

def is_admin(user_id):
    try:
        if user_id in ADMIN_IDS: return True
        u = db.get_user(user_id)
        if not u: return False
        return u[7] == 1
    except: return False

def is_banned(user_id):
    try:
        u = db.get_user(user_id)
        if not u: return False
        return u[8] == 1
    except: return False

def standard_access_mode(user_id):
    if is_admin(user_id): return "admin"
    if db.get_daily_usage(user_id) < DAILY_LIMIT: return "daily"
    balance, _ = db.get_balances(user_id)
    return "balance" if balance > 0 else "none"

def premium_access_mode(user_id):
    if is_admin(user_id): return "admin"
    sub_type, _ = db.get_subscription_status(user_id)
    if sub_type == "premium": return "subscription"
    _, premium_balance = db.get_balances(user_id)
    return "balance" if premium_balance > 0 else "none"

async def send_with_banner(target, text, reply_markup=None, parse_mode=None, user_id=None):
    try:
        if os.path.exists(BANNER_PATH):
            if isinstance(target, Message):
                msg = await target.answer_photo(photo=FSInputFile(BANNER_PATH), caption=text, reply_markup=reply_markup, parse_mode=parse_mode)
            else:
                msg = await target.send_photo(photo=FSInputFile(BANNER_PATH), caption=text, reply_markup=reply_markup, parse_mode=parse_mode)
            if user_id: remember_ui_message(msg, user_id)
            return msg
    except: pass
    if isinstance(target, Message):
        msg = await target.answer(text, reply_markup=reply_markup, parse_mode=parse_mode)
    else:
        msg = await target.send_message(text, reply_markup=reply_markup, parse_mode=parse_mode)
    if user_id: remember_ui_message(msg, user_id)
    return msg

def remember_ui_message(message, user_id=None):
    if message is None or getattr(message, "chat", None) is None: return
    owner_id = user_id or message.chat.id
    user_ui_messages[owner_id] = (message.chat.id, message.message_id)

async def edit_message_in_place(message, text, reply_markup=None, parse_mode=None, user_id=None):
    if user_id is None: user_id = message.chat.id
    try:
        if os.path.exists(BANNER_PATH):
            try:
                media = InputMediaPhoto(media=FSInputFile(BANNER_PATH), caption=text, parse_mode=parse_mode)
                edited = await message.edit_media(media=media, reply_markup=reply_markup)
                remember_ui_message(edited, user_id)
                return edited
            except: pass
        edited = await message.edit_text(text, reply_markup=reply_markup, parse_mode=parse_mode)
        remember_ui_message(edited, user_id)
        return edited
    except Exception as exc:
        if "not modified" in str(exc).lower(): return message
        try:
            edited = await message.edit_caption(caption=text, reply_markup=reply_markup, parse_mode=parse_mode)
            remember_ui_message(edited, user_id)
            return edited
        except:
            try:
                created = await message.answer(text, reply_markup=reply_markup, parse_mode=parse_mode)
                remember_ui_message(created, user_id)
                return created
            except: return None

async def edit_tracked_message(user_id, text, reply_markup=None, parse_mode=None, fallback_message=None):
    kwargs = {}
    if parse_mode is not None: kwargs["parse_mode"] = parse_mode
    ref = user_ui_messages.get(user_id)
    if ref:
        chat_id, message_id = ref
        try:
            if os.path.exists(BANNER_PATH):
                try:
                    media = InputMediaPhoto(media=FSInputFile(BANNER_PATH), caption=text, **kwargs)
                    edited = await bot.edit_message_media(chat_id=chat_id, message_id=message_id, media=media, reply_markup=reply_markup)
                    remember_ui_message(edited, user_id)
                    return edited
                except: pass
            edited = await bot.edit_message_text(chat_id=chat_id, message_id=message_id, text=text, reply_markup=reply_markup, **kwargs)
            remember_ui_message(edited, user_id)
            return edited
        except Exception as exc:
            if "not modified" in str(exc).lower(): return None
            try:
                edited = await bot.edit_message_caption(chat_id=chat_id, message_id=message_id, caption=text, reply_markup=reply_markup, **kwargs)
                remember_ui_message(edited, user_id)
                return edited
            except: pass
    if fallback_message is not None:
        try:
            if os.path.exists(BANNER_PATH):
                try:
                    created = await fallback_message.answer_photo(photo=FSInputFile(BANNER_PATH), caption=text, reply_markup=reply_markup, **kwargs)
                    remember_ui_message(created, user_id)
                    return created
                except: pass
            created = await fallback_message.answer(text, reply_markup=reply_markup, **kwargs)
            remember_ui_message(created, user_id)
            return created
        except: return None
    return None

async def publish_html_report_in_place(user_id, html_bytes, filename, query, result_count, fallback_message):
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="⬅️ В меню", callback_data="back_to_menu")], [InlineKeyboardButton(text="🔍 Новый поиск", callback_data="menu_search")]])
    await send_with_banner(fallback_message, f"✅ Поиск завершён. Найдено записей: {result_count}\n\n📄 HTML-отчёт по запросу: {query}", reply_markup=kb, user_id=user_id)
    try:
        created = await fallback_message.answer_document(document=BufferedInputFile(html_bytes, filename=filename), caption=f"📊 Отчёт по запросу: {query}")
        user_report_messages[user_id] = (created.chat.id, created.message_id)
        return created
    except:
        await edit_tracked_message(user_id, "❌ Не удалось прикрепить HTML-отчёт", reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="⬅️ В меню", callback_data="back_to_menu")]]), fallback_message=fallback_message)
        return None

MAIN_MENU_TEXT = "🐟 FISH OSINT\n\nДеанонимизация и OSINT-анализ публичных данных\n\nВыберите действие:"
SUBSCRIPTION_TEXT = f"⚠️ Перед использованием подпишитесь на канал:\n\n🔗 {REQUIRED_CHANNEL_LINK}\n\nПосле подписки нажмите кнопку ниже 👇"
SEARCH_HELP_TEXT = """🔍 Как работать с поиском?

👤 Физические лица
├ ФИО: Иванов Иван Иванович
└ С датой: Иванов Иван Иванович 11.11.1999

📞 Контакты
├ Телефон: 79612307060
└ E-mail: mail@example.com

🪪 Документы
├ Паспорт/ИНН: 771234567890 или I-ОБ00644804
└ СНИЛС: 123-456-789 01

🚘 Транспорт
├ Госномер: А777АА01
└ VIN-код: XTA21120050123456

🌐 Интернет и Сеть
└ IP-адрес: 8.8.8.8

💬 Социальные сети
├ Telegram: /tg 793828340
└ ВКонтакте: /vk 17975124 
/vk https://vk.ru/id17975124

Используйте данные примеры, чтобы убедиться как работает поиск."""

SEARCH_TAG_PATTERNS = {"/phone":"phone","/fio":"name","/email":"email","/nick":"nick","/passport":"passport","/inn":"inn","/snils":"snils","/vk":"vk","/tg":"telegram","/ip":"ip","/vin":"vin","/car":"car_number","/card":"card","/imei":"imei","/address":"address","/vkosint":"vk_osint"}
SEARCH_TYPE_LABELS = {"phone":"номер телефона","name":"ФИО","email":"email","nick":"никнейм","telegram":"Telegram","ip":"IP-адрес","fio":"ФИО","passport":"паспорт","inn":"ИНН","snils":"СНИЛС","vk":"VK","vk_osint":"VK OSINT","vin":"VIN","car_number":"госномер","card":"банковская карта","imei":"IMEI","address":"адрес","auto":"автоопределение"}

def main_menu_keyboard(user_id):
    rows = [[InlineKeyboardButton(text="🔍 Поиск", callback_data="menu_search")], [InlineKeyboardButton(text="👤 Профиль", callback_data="menu_profile")], [InlineKeyboardButton(text="💰 Прайс", callback_data="menu_pricing")]]
    if is_admin(user_id): rows.insert(0, [InlineKeyboardButton(text="⚙️ Админ-панель", callback_data="admin_panel")])
    return InlineKeyboardMarkup(inline_keyboard=rows)

def subscription_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="📢 Подписаться на канал", url=REQUIRED_CHANNEL_LINK)], [InlineKeyboardButton(text="✅ Я подписался", callback_data="check_subscribe")]])

def admin_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📥 Выдать запросы", callback_data="admin_give")],
        [InlineKeyboardButton(text="📤 Забрать запросы", callback_data="admin_take")],
        [InlineKeyboardButton(text="👑 Выдать админа", callback_data="admin_give_admin")],
        [InlineKeyboardButton(text="🎟 Создать промокод", callback_data="admin_create_promo")],
        [InlineKeyboardButton(text="📋 Список промокодов", callback_data="admin_list_promos")],
        [InlineKeyboardButton(text="🚫 Забанить", callback_data="admin_ban")],
        [InlineKeyboardButton(text="🔓 Разбан", callback_data="admin_unban")],
        [InlineKeyboardButton(text="📢 Рассылка", callback_data="admin_broadcast")],
        [InlineKeyboardButton(text="📋 Все пользователи", callback_data="admin_users")],
        [InlineKeyboardButton(text="📊 Статистика", callback_data="admin_stats")],
        [InlineKeyboardButton(text="👤 Профиль пользователя", callback_data="admin_user_profile")],
        [InlineKeyboardButton(text="⬅️ Назад", callback_data="back_to_menu")]
    ])

async def return_to_admin_panel(message, notice=None):
    panel_text = "⚙️ Админ-панель"
    if notice: panel_text += f"\n\n{notice}"
    return await edit_tracked_message(message.from_user.id, panel_text, reply_markup=admin_keyboard(), fallback_message=message)

def ensure_user_record(user):
    if user is None or getattr(user, "id", None) is None: return
    if not db.get_user(user.id): db.create_user(user.id, getattr(user, "username", None), getattr(user, "first_name", None))

def normalize_telegram_query(query):
    value = (query or "").strip()
    value = re.sub(r"^https?://", "", value, flags=re.I)
    m = re.search(r"(?:^|\.)t\.me/([^/?#]+)", value, re.I)
    if m: value = m.group(1)
    id_match = re.fullmatch(r"id\s*[:#-]?\s*(\d+)", value, re.I)
    if id_match: return id_match.group(1)
    return value.lstrip("@#").strip()

def is_phone_candidate(query, tag="auto"):
    if tag == "phone": return True
    value = query.strip()
    digits = re.sub(r"\D", "", value)
    return tag == "auto" and bool(re.fullmatch(r"\+?[\d\s()\-]+", value)) and 7 <= len(digits) <= 15

def is_telegram_candidate(query, tag="auto"):
    if tag == "telegram": return True
    value = query.strip()
    if tag != "auto": return False
    return bool(re.search(r"(?:t\.me/|^[@#])[A-Za-z0-9_]{3,}", value, re.I) or re.fullmatch(r"\d{5,10}", value))

def detect_search_type(text):
    raw = (text or "").strip()
    lowered = raw.lower()
    for tag, stype in SEARCH_TAG_PATTERNS.items():
        if lowered.startswith(tag): return stype, raw[len(tag):].strip()
    if re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", raw): return "email", raw
    if re.search(r"(?:t\.me/|^[@#])[A-Za-z0-9_]{3,}", raw, re.I): return "telegram", raw
    if re.search(r"(?:vk\.com/|vk\.ru/|^id\s*[:#-]?\s*\d+$)", raw, re.I): return "vk", raw
    if re.fullmatch(r"\d{1,3}(?:\.\d{1,3}){3}", raw): return "ip", raw
    if re.fullmatch(r"\d{3}-\d{3}-\d{3}\s?\d{2}", raw): return "snils", raw
    if re.fullmatch(r"[IVXLCDM]+[-\s]?[А-ЯЁ]{1,3}\s*\d{6,9}", raw, re.I): return "passport", raw
    if re.fullmatch(r"[A-HJ-NPR-Z0-9]{17}", raw, re.I): return "vin", raw
    if re.fullmatch(r"[А-ЯA-Z]\d{3}[А-ЯA-Z]{2}\d{2,3}", raw, re.I): return "car_number", raw
    if re.fullmatch(r"[А-ЯЁA-Z][А-ЯЁA-Z-]+(?:\s+[А-ЯЁA-Z][А-ЯЁA-Z-]+){1,2}(?:\s+\d{2}\.\d{2}\.\d{4})?", raw, re.I): return "name", raw
    return "auto", raw

def infer_nightsearch_type(query, tag="auto"):
    if tag != "auto": return {"name":"fio","telegram":"telegram","vk_osint":"vk","car_number":"car","passport":"passport"}.get(tag, tag)
    value = query.strip()
    if re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", value): return "email"
    if re.search(r"(?:t\.me/|^[@#])[A-Za-z0-9_]{3,}", value, re.I): return "telegram"
    if re.fullmatch(r"\+?[\d\s()\-]+", value) and 7 <= len(re.sub(r"\D", "", value)) <= 15: return "phone"
    if re.fullmatch(r"\d{1,3}(?:\.\d{1,3}){3}", value): return "ip"
    if len(value.split()) >= 2: return "fio"
    return "nick"

def search_progress_text(tag, query):
    pt = infer_nightsearch_type(query, tag) if tag == "auto" else tag
    label = SEARCH_TYPE_LABELS.get(pt, SEARCH_TYPE_LABELS["auto"])
    return f'⠛ Поиск по "{label}":\n\n💬 Поиск: "{query}"\n⏱️ Сбор информации...\n\nПроверяю базы данных...'

@dp.message(Command("cancel"))
async def cancel_handler(message, state):
    cs = await state.get_state()
    if cs is None:
        await send_with_banner(message, "❌ Нет активных операций для отмены", user_id=message.from_user.id)
        return
    await state.clear()
    if is_admin(message.from_user.id): await return_to_admin_panel(message, "❌ Операция отменена")
    else: await send_with_banner(message, "❌ Операция отменена", reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="⬅️ В меню", callback_data="back_to_menu")]]), user_id=message.from_user.id)

@dp.message(Command("start"))
async def start_command(message):
    uid = message.from_user.id
    if is_banned(uid):
        await send_with_banner(message, "🚫 Вы забанены!", user_id=uid)
        return
    if not await check_subscription(uid):
        await send_with_banner(message, SUBSCRIPTION_TEXT, reply_markup=subscription_keyboard(), user_id=uid)
        return
    ensure_user_record(message.from_user)
    await send_with_banner(message, MAIN_MENU_TEXT, reply_markup=main_menu_keyboard(uid), user_id=uid)

@dp.callback_query(F.data == "check_subscribe")
async def check_subscribe_callback(callback):
    uid = callback.from_user.id
    if is_banned(uid):
        await callback.answer("🚫 Вы забанены!", show_alert=True)
        return
    if await check_subscription(uid):
        ensure_user_record(callback.from_user)
        await edit_message_in_place(callback.message, MAIN_MENU_TEXT, reply_markup=main_menu_keyboard(uid), user_id=uid)
        await callback.answer("✅ Подписка подтверждена!")
    else:
        await callback.answer("❌ Вы еще не подписались на канал!", show_alert=True)

@dp.callback_query(F.data == "back_to_menu")
async def back_to_menu(callback, state):
    uid = callback.from_user.id
    await state.clear()
    promo_users.pop(uid, None)
    if is_banned(uid):
        await callback.answer("🚫 Вы забанены!", show_alert=True)
        return
    if not await check_subscription(uid):
        await edit_message_in_place(callback.message, SUBSCRIPTION_TEXT, reply_markup=subscription_keyboard(), user_id=uid)
        await callback.answer()
        return
    ensure_user_record(callback.from_user)
    await edit_message_in_place(callback.message, MAIN_MENU_TEXT, reply_markup=main_menu_keyboard(uid), user_id=uid)
    await callback.answer()

@dp.callback_query(F.data == "menu_profile")
async def profile(callback):
    uid = callback.from_user.id
    promo_users.pop(uid, None)
    if is_banned(uid):
        await callback.answer("🚫 Вы забанены!", show_alert=True)
        return
    ensure_user_record(callback.from_user)
    user = db.get_user(uid)
    if not user:
        await callback.answer("Ошибка", show_alert=True)
        return
    sub_type, sub_until = db.get_subscription_status(uid)
    daily_used = db.get_daily_usage(uid)
    balance, premium_balance = db.get_balances(uid)
    daily_limit_display = "∞" if is_admin(uid) else f"{daily_used}/{DAILY_LIMIT}"
    if sub_type == "none": sub_status = "Нет подписки"
    elif sub_type == "expired": sub_status = "Истекла"
    else:
        sub_status = f"{sub_type.upper()}"
        if sub_until: sub_status += f"\nДо: {sub_until.strftime('%d.%m.%Y %H:%M')}"
    text = f"👤 ПРОФИЛЬ\n\nID: {user[0]}\nИмя: {user[2] or '—'}\nОбычных запросов: {balance}\nПремиум запросов: {premium_balance}\nПодписка: {sub_status}\nСегодня: {daily_limit_display}"
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🎫 Активировать промокод", callback_data="activate_promo")], [InlineKeyboardButton(text="⬅️ Назад", callback_data="back_to_menu")]])
    await edit_message_in_place(callback.message, text, reply_markup=kb, user_id=uid)
    await callback.answer()

@dp.callback_query(F.data == "menu_pricing")
async def pricing(callback):
    uid = callback.from_user.id
    if is_banned(uid):
        await callback.answer("🚫 Вы забанены!", show_alert=True)
        return
    text = """💰 ПРАЙС-ЛИСТ

━━━━━━━━━━━━━━━━━━━━━━━━
⭐ ПРЕМИУМ ПОДПИСКА
━━━━━━━━━━━━━━━━━━━━━━━━

1 день — 25 ⭐️
1 неделя — 100 ⭐️
1 месяц — 175 ⭐️
Бесконечная — 300 ⭐️

━━━━━━━━━━━━━━━━━━━━━━━━
📌 ЧТО ДАЁТ ПРЕМИУМ?
━━━━━━━━━━━━━━━━━━━━━━━━

✅ Без дневного лимита
✅ Расширенный поиск
✅ Onux API (полный доступ)
✅ Полный VK OSINT анализ

━━━━━━━━━━━━━━━━━━━━━━━━
💳 СПОСОБЫ ОПЛАТЫ
━━━━━━━━━━━━━━━━━━━━━━━━

💠 Telegram Stars (⭐️)

━━━━━━━━━━━━━━━━━━━━━━━━
📞 ДЛЯ ПОКУПКИ ПИШИТЕ:
━━━━━━━━━━━━━━━━━━━━━━━━"""
    for c in PAYMENT_CONTACTS: text += f"\n{c}"
    text += "\n\n━━━━━━━━━━━━━━━━━━━━━━━━\n<i>После оплаты отправьте скриншот менеджеру</i>"
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⭐ 1 день - 25⭐", callback_data="buy_1day")],
        [InlineKeyboardButton(text="⭐ 1 неделя - 100⭐", callback_data="buy_1week")],
        [InlineKeyboardButton(text="⭐ 1 месяц - 175⭐", callback_data="buy_1month")],
        [InlineKeyboardButton(text="⭐ Бесконечная - 300⭐", callback_data="buy_unlimited")],
        [InlineKeyboardButton(text="📞 Написать менеджеру", url="https://t.me/ipraf")],
        [InlineKeyboardButton(text="⬅️ Назад", callback_data="back_to_menu")]
    ])
    await edit_message_in_place(callback.message, text, reply_markup=kb, parse_mode="HTML", user_id=uid)
    await callback.answer()

@dp.callback_query(F.data.startswith("buy_"))
async def buy_subscription(callback):
    uid = callback.from_user.id
    if is_banned(uid):
        await callback.answer("🚫 Вы забанены!", show_alert=True)
        return
    sub_key = callback.data.replace("buy_", "")
    if sub_key not in SUBSCRIPTION_PRICES:
        await callback.answer("❌ Неверный тариф", show_alert=True)
        return
    sub = SUBSCRIPTION_PRICES[sub_key]
    text = f"""💳 ОФОРМЛЕНИЕ ПОДПИСКИ

━━━━━━━━━━━━━━━━━━━━━━━━
Тариф: {sub['label']}
Цена: {sub['price']} ⭐️
━━━━━━━━━━━━━━━━━━━━━━━━

📌 Для оплаты напишите:
{', '.join(PAYMENT_CONTACTS)}

📸 После оплаты отправьте скриншот

━━━━━━━━━━━━━━━━━━━━━━━━
<i>Подписка активируется в течение 5 минут</i>"""
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="📞 Написать менеджеру", url="https://t.me/ipraf")], [InlineKeyboardButton(text="⬅️ Назад", callback_data="menu_pricing")]])
    await edit_message_in_place(callback.message, text, reply_markup=kb, parse_mode="HTML", user_id=uid)
    await callback.answer()

@dp.callback_query(F.data == "menu_search")
async def menu_search(callback, state):
    uid = callback.from_user.id
    await state.clear()
    if is_banned(uid):
        await callback.answer("🚫 Вы забанены!", show_alert=True)
        return
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="📌 Стандартный (3/день)", callback_data="search_standard")], [InlineKeyboardButton(text="⭐ Премиум (подписка/запрос)", callback_data="search_premium")], [InlineKeyboardButton(text="⬅️ Назад", callback_data="back_to_menu")]])
    await edit_message_in_place(callback.message, SEARCH_HELP_TEXT, reply_markup=kb, user_id=uid)
    await callback.answer()

@dp.callback_query(F.data == "search_standard")
async def standard_search_start(callback, state):
    uid = callback.from_user.id
    if is_banned(uid):
        await callback.answer("🚫 Вы забанены!", show_alert=True)
        return
    am = standard_access_mode(uid)
    daily_used = db.get_daily_usage(uid)
    balance, _ = db.get_balances(uid)
    if am == "none":
        await callback.answer(f"❌ Дневной лимит исчерпан ({daily_used}/{DAILY_LIMIT}) и обычных запросов нет", show_alert=True)
        return
    daily_remaining = "∞" if is_admin(uid) else max(0, DAILY_LIMIT - daily_used)
    text = f"{SEARCH_HELP_TEXT}\n\n🔹 Бесплатно сегодня: {daily_remaining}\n🎟 Обычных запросов: {'∞' if is_admin(uid) else balance}\n\nОтправьте запрос одним сообщением."
    await edit_message_in_place(callback.message, text, user_id=uid)
    await state.set_state(SearchStates.waiting_query)
    await state.update_data(search_type="standard")
    await callback.answer()

@dp.callback_query(F.data == "search_premium")
async def premium_search_start(callback, state):
    uid = callback.from_user.id
    if is_banned(uid):
        await callback.answer("🚫 Вы забанены!", show_alert=True)
        return
    am = premium_access_mode(uid)
    if am == "none":
        await callback.answer("❌ Нужна PREMIUM-подписка или хотя бы один премиум-запрос", show_alert=True)
        return
    _, premium_balance = db.get_balances(uid)
    access_label = {"admin":"безлимит администратора","subscription":"PREMIUM-подписка","balance":f"премиум-запросов: {premium_balance}"}[am]
    text = f"{SEARCH_HELP_TEXT}\n\n⭐ Доступ: {access_label}\n\nОтправьте запрос одним сообщением."
    await edit_message_in_place(callback.message, text, user_id=uid)
    await state.set_state(SearchStates.waiting_query)
    await state.update_data(search_type="premium", premium_access=am)
    await callback.answer()

def generate_html_report(results, query, search_type):
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    html_template = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<title>FISH OSINT — Отчёт</title>
<style>
body{{background:#0a0a0a;color:#e0e0e0;font-family:Arial;padding:20px}}
.container{{max-width:1200px;margin:0 auto;background:#111;border-radius:20px;padding:30px;border:1px solid #ff1a1a55}}
.header{{display:flex;justify-content:space-between;border-bottom:2px solid #ff1a1a33;padding-bottom:20px}}
.logo{{font-size:28px;font-weight:800;color:#ff1a1a}}
.badge{{background:#1a0a0a;padding:6px 16px;border-radius:30px;color:#ff4444;border:1px solid #ff1a1a44}}
.query-block{{background:#0d0808;border-radius:14px;padding:18px 24px;margin:20px 0;border-left:4px solid #ff1a1a}}
.query-text{{font-size:20px;font-weight:600;color:#ff1a1a}}
.stats-grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(120px,1fr));gap:12px;margin:20px 0}}
.stat-card{{background:#0d0808;border-radius:14px;padding:14px;text-align:center;border:1px solid #ff1a1a22}}
.stat-card .number{{font-size:28px;font-weight:700;color:#ff1a1a}}
.stat-card .label{{font-size:12px;color:#ff6666}}
.section{{background:#0d0808;border-radius:14px;margin-top:16px;border:1px solid #ff1a1a22;overflow:hidden}}
.section-header{{padding:14px 20px;display:flex;justify-content:space-between;cursor:pointer;color:#ff4444}}
.section-body{{padding:16px 20px;border-top:1px solid #ff1a1a11}}
.record-item{{display:flex;flex-direction:column;padding:4px 0}}
.record-item .key{{font-size:11px;color:#ff6666;text-transform:uppercase}}
.record-item .value{{font-size:14px;color:#e8e8e8;word-break:break-word;cursor:pointer;padding:2px 6px;border-radius:4px}}
.record-item .value:hover{{background:#1a0a0a;color:#ff1a1a}}
.footer{{margin-top:30px;padding-top:16px;border-top:1px solid #ff1a1a22;display:flex;justify-content:space-between;font-size:12px;color:#ff5555}}
</style>
</head>
<body>
<div class="container">
<div class="header"><span class="logo">🐟 FISH OSINT</span><span class="badge">Отчёт готов</span></div>
<div class="query-block"><span class="query-text">🔍 {html_lib.escape(query)}</span><span>📌 {html_lib.escape(search_type.upper())} · 🕒 {ts}</span></div>
<div class="stats-grid"><div class="stat-card"><div class="number">{len(results)}</div><div class="label">Записей</div></div></div>
"""
    for r in results[:10]:
        html_template += f'<div class="section"><div class="section-header">📁 {html_lib.escape(str(r.get("source","Неизвестно")))}</div><div class="section-body">'
        for k, v in r.get("data", {}).items():
            if v:
                html_template += f'<div class="record-item"><span class="key">{html_lib.escape(str(k))}</span><span class="value" onclick="copyText(this)">{html_lib.escape(str(v)[:500])}</span></div>'
        html_template += '</div></div>'
    html_template += f"""
<div class="footer"><span>🐟 FISH OSINT</span><span>🔴 Нажмите на значение, чтобы скопировать</span><span>{ts}</span></div>
</div>
<script>
function copyText(e){{const t=e.textContent.trim();if(!t)return;if(navigator.clipboard&&navigator.clipboard.writeText){{navigator.clipboard.writeText(t).then(()=>{{showFeedback(e,t)}}).catch(()=>{{fallbackCopy(t,e)}})}}else{{fallbackCopy(t,e)}}}}
function fallbackCopy(t,e){{const a=document.createElement('textarea');a.value=t;a.style.position='fixed';a.style.left='-9999px';document.body.appendChild(a);a.select();try{{document.execCommand('copy');showFeedback(e,t)}}catch(er){{}}document.body.removeChild(a)}}
function showFeedback(e,t){{const o=e.textContent;e.textContent='✅ '+t;e.style.color='#ff1a1a';setTimeout(function(){{e.textContent=o;e.style.color=''}},1500)}}
</script>
</body>
</html>"""
    return html_template

SEARCH_EXECUTOR = ThreadPoolExecutor(max_workers=16)

async def run_tasks_parallel(tasks):
    if not tasks: return []
    loop = asyncio.get_event_loop()
    gathered = await asyncio.gather(*[loop.run_in_executor(SEARCH_EXECUTOR, t) for t in tasks], return_exceptions=True)
    out = []
    for res in gathered:
        if isinstance(res, Exception):
            logger.warning(f"Search source error: {res}")
            continue
        if isinstance(res, list): out.extend(res)
        elif isinstance(res, dict): out.append(res)
    return out

@dp.message(SearchStates.waiting_query)
async def process_search(message, state):
    try:
        text = (message.text or "").strip()
        uid = message.from_user.id
        if is_banned(uid):
            await send_with_banner(message, "🚫 Вы забанены!", user_id=uid)
            await state.clear()
            return
        data = await state.get_data()
        search_type = data.get("search_type", "standard")
        if text.lower() == "/cancel":
            await send_with_banner(message, "❌ Поиск отменен", reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="⬅️ В меню", callback_data="back_to_menu")]]), user_id=uid)
            await state.clear()
            return
        tag, query = detect_search_type(text)
        if not query:
            await send_with_banner(message, "❌ Пустой запрос. Отправьте значение для поиска.", user_id=uid)
            await state.clear()
            return
        await send_with_banner(message, search_progress_text(tag, query), user_id=uid)
        try:
            search_access = "admin"
            if search_type == "standard":
                search_access = standard_access_mode(uid)
                if search_access == "none":
                    await send_with_banner(message, "❌ Дневной лимит исчерпан и обычных запросов нет!", reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="💰 Прайс", callback_data="menu_pricing")], [InlineKeyboardButton(text="⬅️ В меню", callback_data="back_to_menu")]]), user_id=uid)
                    await state.clear()
                    return
            elif search_type == "premium":
                search_access = premium_access_mode(uid)
                if search_access == "none":
                    await send_with_banner(message, "❌ Нужна PREMIUM-подписка или премиум-запрос.", reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="💰 Прайс", callback_data="menu_pricing")], [InlineKeyboardButton(text="⬅️ В меню", callback_data="back_to_menu")]]), user_id=uid)
                    await state.clear()
                    return
            results = []
            tasks = []
            is_premium = (search_type == "premium")
            phone_candidate = is_phone_candidate(query, tag)
            telegram_candidate = is_telegram_candidate(query, tag)
            night_type = infer_nightsearch_type(query, tag)
            def _nightsearch():
                try:
                    r = nightsearch.search(query, night_type)
                    items = nightsearch.get_results_list(r)
                    if items: return [{"source": f"🌙 NightSearch ({night_type})", "data": item} for item in items]
                except: return None
            tasks.append(_nightsearch)
            if tag in ["phone", "name", "email", "vk", "auto"]:
                def _infinity():
                    items = []
                    try:
                        it = "fio" if tag == "name" else tag if tag != "auto" else "auto"
                        ir = infinity.search(query, it)
                        if ir.get("success"):
                            for item in infinity.get_results_list(ir):
                                if item: items.append(item)
                    except: pass
                    return items or None
                tasks.append(_infinity)
            if tag == "vk" or tag == "vk_osint" or (tag == "auto" and ("vk.com" in query.lower() or "vk.ru" in query.lower() or query.isdigit())):
                def _vkosint():
                    try:
                        vr = vk_osint.search(query)
                        if vr and vr.get("modules"):
                            items = vk_osint.get_results_list(vr)
                            if items: return items
                    except: return None
                tasks.append(_vkosint)
            if tag == "telegram" or telegram_candidate or (tag == "auto" and (query.startswith("@") or query.isdigit())):
                clean_tg = normalize_telegram_query(query)
                def _tg_char():
                    try:
                        r = telegram_characteristics.search(clean_tg)
                        return telegram_characteristics.get_results_list(r) or None
                    except: return None
                tasks.append(_tg_char)
                def _depsearch_tg():
                    try:
                        r = depsearch.search_telegram(clean_tg)
                        if "error" not in r:
                            items = depsearch.get_results_list(r)
                            if items: return [{"source": "💬 DepSearch (Telegram)", "data": item} for item in items]
                    except: return None
                tasks.append(_depsearch_tg)
                def _francecore_tg():
                    try:
                        r = francecore.search(clean_tg, "telegram")
                        items = francecore.get_results_list(r)
                        if items: return [{"source": "🇫🇷 FranceCore (Telegram)", "data": item} for item in items]
                    except: return None
                tasks.append(_francecore_tg)
            if tag in ["name", "auto"]:
                is_name = bool(re.search(r'[А-Яа-я]+\s+[А-Яа-я]+\s*[А-Яа-я]*', query)) and len(query) > 5
                if is_name:
                    def _depsearch_name():
                        try:
                            r = depsearch.search_name(query)
                            if "error" not in r:
                                items = depsearch.get_results_list(r)
                                if items: return [{"source": "👤 DepSearch (ФИО)", "data": item} for item in items]
                        except: return None
                    tasks.append(_depsearch_name)
            if phone_candidate:
                def _jitler_phone():
                    try:
                        r = jitler.search_phone(query)
                        items = jitler.get_results_list(r)
                        if items: return [{"source": "📞 Jitler (номер телефона)", "data": item} for item in items]
                    except: return None
                tasks.append(_jitler_phone)
                def _francecore_phone():
                    try:
                        r = francecore.search(query, "phone")
                        items = francecore.get_results_list(r)
                        if items: return [{"source": "🇫🇷 FranceCore (телефон)", "data": item} for item in items]
                    except: return None
                tasks.append(_francecore_phone)
                def _depsearch_phone():
                    try:
                        r = depsearch.search_phone(query)
                        if "error" not in r:
                            items = depsearch.get_results_list(r)
                            if items: return [{"source": "📞 DepSearch (телефон)", "data": item} for item in items]
                    except: return None
                tasks.append(_depsearch_phone)
                def _leakcheck():
                    try:
                        r = leakcheck.search_phone(query)
                        if r.get("success") and r.get("sources"):
                            return [{"source": "📞 Утечки данных", "data": item} for item in r["sources"][:5]]
                    except: return None
                tasks.append(_leakcheck)
                def _truecaller():
                    try:
                        r = truecaller.search(query)
                        if r.get("success"):
                            data = {k: v for k, v in r.items() if k != "success" and v}
                            if data: return [{"source": "📞 Телефонный справочник", "data": data}]
                    except: return None
                tasks.append(_truecaller)
            if tag == "vk" or (tag == "auto" and (query.isdigit() or "vk.com" in query.lower() or "vk.ru" in query.lower())):
                vk_id = VKParser.parse_vk_id(query) or query
                def _jitler_vk():
                    try:
                        r = jitler.search("vk", vk_id)
                        if "error" not in r and r.get("response"):
                            data = r["response"]
                            if data: return [{"source": "🔗 Jitler (VK)", "data": data}]
                    except: return None
                tasks.append(_jitler_vk)
                def _depsearch_vk():
                    try:
                        r = depsearch.search_vk(vk_id)
                        if "error" not in r:
                            items = depsearch.get_results_list(r)
                            if items: return [{"source": "🔗 DepSearch (VK)", "data": item} for item in items]
                    except: return None
                tasks.append(_depsearch_vk)
            if tag == "email" or (tag == "auto" and "@" in query and "." in query):
                def _depsearch_email():
                    try:
                        r = depsearch.search_email(query)
                        if "error" not in r:
                            items = depsearch.get_results_list(r)
                            if items: return [{"source": "📧 DepSearch (email)", "data": item} for item in items]
                    except: return None
                tasks.append(_depsearch_email)
            if tag == "nick" or (tag == "auto" and (query.startswith("@") or len(query) < 20)):
                clean_q = query.replace("@", "")
                def _depsearch_nick():
                    try:
                        r = depsearch.search_nick(clean_q)
                        if "error" not in r:
                            items = depsearch.get_results_list(r)
                            if items: return [{"source": "🎭 DepSearch (ник)", "data": item} for item in items]
                    except: return None
                tasks.append(_depsearch_nick)
            if tag == "ip" or (tag == "auto" and re.match(r'^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}$', query)):
                def _depsearch_ip():
                    try:
                        r = depsearch.search_ip(query)
                        if "error" not in r:
                            items = depsearch.get_results_list(r)
                            if items: return [{"source": "🌐 DepSearch (IP)", "data": item} for item in items]
                    except: return None
                tasks.append(_depsearch_ip)
            if tag == "passport" or (tag == "auto" and re.search(r'\d{10,11}', query) and len(query) >= 10):
                def _depsearch_passport():
                    try:
                        r = depsearch.search_passport(query)
                        if "error" not in r:
                            items = depsearch.get_results_list(r)
                            if items: return [{"source": "🪪 DepSearch (паспорт)", "data": item} for item in items]
                    except: return None
                tasks.append(_depsearch_passport)
            if tag == "inn" or (tag == "auto" and re.search(r'\d{10,13}', query) and len(query) >= 10):
                def _depsearch_inn():
                    try:
                        r = depsearch.search_inn(query)
                        if "error" not in r:
                            items = depsearch.get_results_list(r)
                            if items: return [{"source": "🔢 DepSearch (ИНН)", "data": item} for item in items]
                    except: return None
                tasks.append(_depsearch_inn)
            if tag == "snils" or (tag == "auto" and re.search(r'\d{3}-\d{3}-\d{3} \d{2}', query)):
                def _depsearch_snils():
                    try:
                        r = depsearch.search_snils(query)
                        if "error" not in r:
                            items = depsearch.get_results_list(r)
                            if items: return [{"source": "🆔 DepSearch (СНИЛС)", "data": item} for item in items]
                    except: return None
                tasks.append(_depsearch_snils)
            if tag == "vin" or (tag == "auto" and re.search(r'[A-HJ-NPR-Z0-9]{17}', query) and len(query) == 17):
                def _depsearch_vin():
                    try:
                        r = depsearch.search_vin(query)
                        if "error" not in r:
                            items = depsearch.get_results_list(r)
                            if items: return [{"source": "🚗 DepSearch (VIN)", "data": item} for item in items]
                    except: return None
                tasks.append(_depsearch_vin)
            if tag == "car_number" or (tag == "auto" and re.search(r'[А-ЯA-Z]{1}\d{3}[А-ЯA-Z]{2}\d{2,3}', query.upper())):
                def _depsearch_car():
                    try:
                        r = depsearch.search_car_number(query)
                        if "error" not in r:
                            items = depsearch.get_results_list(r)
                            if items: return [{"source": "🚘 DepSearch (госномер)", "data": item} for item in items]
                    except: return None
                tasks.append(_depsearch_car)
            if tag == "card" or (tag == "auto" and re.search(r'\d{16}', query) and len(query) == 16):
                def _depsearch_card():
                    try:
                        r = depsearch.search_card(query)
                        if "error" not in r:
                            items = depsearch.get_results_list(r)
                            if items: return [{"source": "💳 DepSearch (карта)", "data": item} for item in items]
                    except: return None
                tasks.append(_depsearch_card)
            if tag == "imei" or (tag == "auto" and re.search(r'\d{15}', query) and len(query) == 15):
                def _depsearch_imei():
                    try:
                        r = depsearch.search_imei(query)
                        if "error" not in r:
                            items = depsearch.get_results_list(r)
                            if items: return [{"source": "📟 DepSearch (IMEI)", "data": item} for item in items]
                    except: return None
                tasks.append(_depsearch_imei)
            if tag == "address" or (tag == "auto" and len(query) > 10):
                def _depsearch_address():
                    try:
                        r = depsearch.search_address(query)
                        if "error" not in r:
                            items = depsearch.get_results_list(r)
                            if items: return [{"source": "📍 DepSearch (адрес)", "data": item} for item in items]
                    except: return None
                tasks.append(_depsearch_address)
            if is_premium:
                def _onux():
                    try:
                        st = tag
                        if tag == "tg": st = "tg"
                        elif tag == "name": st = "fio"
                        r = onux.search(query, st if st != "auto" else "phone")
                        if r.get("success") and r.get("data"):
                            data = r.get("data", {})
                            if data.get("results"):
                                return [{"source": "🔮 Onux", "data": res.get("fields", {})} for res in data["results"][:5]]
                    except: return None
                tasks.append(_onux)
            extra_results = await run_tasks_parallel(tasks)
            results.extend(extra_results)
            if not results:
                await send_with_banner(message, "❌ Данные не найдены", reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="⬅️ В меню", callback_data="back_to_menu")]]), user_id=uid)
                await state.clear()
                return
            if search_type == "standard" and search_access == "daily":
                db.increment_daily_usage(uid)
            elif search_type == "standard" and search_access == "balance":
                if not db.consume_balance(uid, False):
                    await send_with_banner(message, "❌ Не удалось списать обычный запрос.", reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="⬅️ В меню", callback_data="back_to_menu")]]), user_id=uid)
                    await state.clear()
                    return
            elif search_type == "premium" and search_access == "balance":
                if not db.consume_balance(uid, True):
                    await send_with_banner(message, "❌ Премиум-запрос уже использован или недоступен.", reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="⬅️ В меню", callback_data="back_to_menu")]]), user_id=uid)
                    await state.clear()
                    return
            html_report = generate_html_report(results, query, search_type)
            html_bytes = html_report.encode('utf-8')
            db.save_search_history(uid, search_type, query, json.dumps(results, ensure_ascii=False))
            await publish_html_report_in_place(uid, html_bytes, f"report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html", query, len(results), message)
        except Exception as e:
            logger.error(f"Search error: {e}")
            await send_with_banner(message, f"❌ Ошибка: {str(e)}", reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="⬅️ В меню", callback_data="back_to_menu")]]), user_id=uid)
        await state.clear()
    except Exception as e:
        logger.error(f"Process search error: {e}")
        await send_with_banner(message, f"❌ Ошибка: {str(e)}", user_id=message.from_user.id)
        await state.clear()

@dp.callback_query(F.data == "activate_promo")
async def activate_promo_start(callback):
    uid = callback.from_user.id
    if is_banned(uid):
        await callback.answer("🚫 Вы забанены!", show_alert=True)
        return
    promo_users[uid] = True
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="⬅️ В профиль", callback_data="menu_profile")]])
    await edit_message_in_place(callback.message, "🎫 Введите промокод:\n\nПромокод состоит из 8 символов (буквы и цифры)\nПример: A7B3C9D1\n\n❗️ Введите промокод в ответ на это сообщение", reply_markup=kb, user_id=uid)
    await callback.answer()

@dp.message(Command("promo"))
async def promo_command(message):
    uid = message.from_user.id
    if is_banned(uid):
        await send_with_banner(message, "🚫 Вы забанены!", user_id=uid)
        return
    ensure_user_record(message.from_user)
    promo_users[uid] = True
    await send_with_banner(message, "🎫 Введите промокод:\n\nПромокод состоит из 8 символов (буквы и цифры)\nПример: A7B3C9D1\n\n❗️ Введите промокод в ответ на это сообщение", user_id=uid)

@dp.message(F.text)
async def handle_promo_input(message, state):
    uid = message.from_user.id
    cs = await state.get_state()
    if cs and cs.startswith("AdminStates"): raise SkipHandler
    if cs and cs.startswith("SearchStates"): raise SkipHandler
    raw = (message.text or "").strip()
    is_tagged = any(raw.lower().startswith(tag) for tag in SEARCH_TAG_PATTERNS)
    if raw.startswith("/") and not is_tagged: raise SkipHandler
    if uid not in promo_users:
        if is_banned(uid):
            await send_with_banner(message, "🚫 Вы забанены!", user_id=uid)
            return
        if not await check_subscription(uid):
            await send_with_banner(message, SUBSCRIPTION_TEXT, reply_markup=subscription_keyboard(), user_id=uid)
            return
        ensure_user_record(message.from_user)
        await state.set_state(SearchStates.waiting_query)
        await state.update_data(search_type="standard", auto_started=True)
        await process_search(message, state)
        return
    if is_banned(uid):
        await send_with_banner(message, "🚫 Вы забанены!", user_id=uid)
        promo_users.pop(uid, None)
        return
    promo_users.pop(uid, None)
    code = message.text.strip().upper()
    if not code or len(code) < 4:
        await send_with_banner(message, "❌ Неверный формат промокода.", reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="👤 В профиль", callback_data="menu_profile")]]), user_id=uid)
        return
    ensure_user_record(message.from_user)
    promo, error = db.use_promo(code, uid)
    if error:
        await send_with_banner(message, f"❌ {error}", reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="👤 В профиль", callback_data="menu_profile")]]), user_id=uid)
        return
    reward_type, reward_value, reward_label = promo[2], int(promo[3]), promo[4]
    notice = ""
    if reward_type == "balance":
        db.update_balance(uid, reward_value, False)
        notice = f"✅ Промокод активирован!\n\n🎁 Получено: {reward_value} обычных запросов\n📝 {reward_label}"
    elif reward_type == "premium_balance":
        db.update_balance(uid, reward_value, True)
        notice = f"✅ Промокод активирован!\n\n⭐ Получено: {reward_value} премиум запросов\n📝 {reward_label}"
    elif reward_type == "subscription":
        db.update_subscription(uid, "premium", reward_value)
        notice = f"✅ Промокод активирован!\n\n👑 Получена подписка PREMIUM на {reward_value} дней\n📝 {reward_label}"
    await show_profile(message, uid, notice=notice)

async def show_profile(message, uid, notice=None):
    user = db.get_user(uid)
    if not user: return
    sub_type, sub_until = db.get_subscription_status(uid)
    daily_used = db.get_daily_usage(uid)
    balance, premium_balance = db.get_balances(uid)
    daily_limit_display = "∞" if is_admin(uid) else f"{daily_used}/{DAILY_LIMIT}"
    if sub_type == "none": sub_status = "Нет подписки"
    elif sub_type == "expired": sub_status = "Истекла"
    else:
        sub_status = f"{sub_type.upper()}"
        if sub_until: sub_status += f"\nДо: {sub_until.strftime('%d.%m.%Y %H:%M')}"
    text = f"👤 ПРОФИЛЬ\n\n"
    if notice: text += f"{notice}\n\n"
    text += f"ID: {user[0]}\nИмя: {user[2] or '—'}\nОбычных запросов: {balance}\nПремиум запросов: {premium_balance}\nПодписка: {sub_status}\nСегодня: {daily_limit_display}"
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🎫 Активировать промокод", callback_data="activate_promo")], [InlineKeyboardButton(text="⬅️ Назад", callback_data="back_to_menu")]])
    await send_with_banner(message, text, reply_markup=kb, user_id=uid)

@dp.callback_query(F.data == "admin_panel")
async def admin_panel(callback, state):
    if not is_admin(callback.from_user.id):
        await callback.answer("Доступ запрещён!", show_alert=True)
        return
    await state.clear()
    promo_users.pop(callback.from_user.id, None)
    await edit_message_in_place(callback.message, "⚙️ Админ-панель", reply_markup=admin_keyboard(), user_id=callback.from_user.id)
    await callback.answer()

@dp.callback_query(F.data == "admin_give")
async def admin_give(callback, state):
    if not is_admin(callback.from_user.id):
        await callback.answer("Доступ запрещён!", show_alert=True)
        return
    await state.clear()
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🔎 Обычные запросы", callback_data="admin_grant_standard")], [InlineKeyboardButton(text="⭐ Премиум-запросы", callback_data="admin_grant_premium")], [InlineKeyboardButton(text="👑 PREMIUM-подписка", callback_data="admin_grant_subscription")], [InlineKeyboardButton(text="⬅️ Назад", callback_data="admin_panel")]])
    await edit_message_in_place(callback.message, "📥 *Что выдать пользователю?*\n\nВыберите тип начисления:", parse_mode="Markdown", reply_markup=kb)
    await callback.answer()

@dp.callback_query(F.data.startswith("admin_grant_"))
async def admin_grant_type(callback, state):
    if not is_admin(callback.from_user.id):
        await callback.answer("Доступ запрещён!", show_alert=True)
        return
    gt = callback.data.removeprefix("admin_grant_")
    settings = {"standard": ("обычных запросов", "КОЛИЧЕСТВО", "123456789 10"), "premium": ("премиум-запросов", "КОЛИЧЕСТВО", "123456789 5"), "subscription": ("дней PREMIUM-подписки", "ДНИ", "123456789 30")}
    if gt not in settings:
        await callback.answer("Неизвестный тип начисления", show_alert=True)
        return
    label, vname, example = settings[gt]
    await state.set_state(AdminStates.waiting_admin_input)
    await state.update_data(admin_action="give", admin_grant_type=gt)
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="⬅️ Назад", callback_data="admin_give")]])
    await edit_message_in_place(callback.message, f"📥 *Выдать {label}*\n\nВведите ID пользователя и {vname.lower()} через пробел:\nПример: `{example}`", parse_mode="Markdown", reply_markup=kb, user_id=callback.from_user.id)
    await callback.answer()

@dp.callback_query(F.data == "admin_take")
async def admin_take(callback, state):
    if not is_admin(callback.from_user.id):
        await callback.answer("Доступ запрещён!", show_alert=True)
        return
    await state.set_state(AdminStates.waiting_admin_input)
    await state.update_data(admin_action="take")
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="⬅️ Назад", callback_data="admin_panel")]])
    await edit_message_in_place(callback.message, "📤 *Забрать запросы*\n\nВведите ID пользователя и количество через пробел:\nПример: `123456789 5`", parse_mode="Markdown", reply_markup=kb)
    await callback.answer()

@dp.callback_query(F.data == "admin_give_admin")
async def admin_give_admin(callback, state):
    if not is_admin(callback.from_user.id):
        await callback.answer("Доступ запрещён!", show_alert=True)
        return
    await state.set_state(AdminStates.waiting_admin_input)
    await state.update_data(admin_action="give_admin")
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="⬅️ Назад", callback_data="admin_panel")]])
    await edit_message_in_place(callback.message, "👑 *Выдать админа*\n\nВведите ID пользователя:", parse_mode="Markdown", reply_markup=kb)
    await callback.answer()

@dp.callback_query(F.data == "admin_ban")
async def admin_ban(callback, state):
    if not is_admin(callback.from_user.id):
        await callback.answer("Доступ запрещён!", show_alert=True)
        return
    await state.set_state(AdminStates.waiting_admin_input)
    await state.update_data(admin_action="ban")
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="⬅️ Назад", callback_data="admin_panel")]])
    await edit_message_in_place(callback.message, "🚫 *Забанить пользователя*\n\nВведите ID пользователя:", parse_mode="Markdown", reply_markup=kb)
    await callback.answer()

@dp.callback_query(F.data == "admin_unban")
async def admin_unban(callback, state):
    if not is_admin(callback.from_user.id):
        await callback.answer("Доступ запрещён!", show_alert=True)
        return
    await state.set_state(AdminStates.waiting_admin_input)
    await state.update_data(admin_action="unban")
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="⬅️ Назад", callback_data="admin_panel")]])
    await edit_message_in_place(callback.message, "🔓 *Разбан пользователя*\n\nВведите ID пользователя:", parse_mode="Markdown", reply_markup=kb)
    await callback.answer()

@dp.callback_query(F.data == "admin_users")
async def admin_users(callback):
    if not is_admin(callback.from_user.id):
        await callback.answer("Доступ запрещён!", show_alert=True)
        return
    users = db.get_all_users()
    total, banned, admins = len(users), sum(1 for u in users if u[8] == 1), sum(1 for u in users if u[7] == 1)
    owners = sum(1 for u in users if u[0] in ADMIN_IDS)
    text = f"👥 *Пользователи*\n\n👤 Всего: {total}\n🚫 Забанено: {banned}\n⚙️ Админов: {admins}\n👑 Владельцев: {owners}\n\n📋 *Последние 10:*\n"
    for u in users[-10:]:
        status = "🚫" if u[8] == 1 else "✅"
        name = f"@{u[1]}" if u[1] else f"ID:{u[0]}"
        text += f"{status} {name} — {u[3] or 0} зап.\n"
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="⬅️ Назад", callback_data="admin_panel")]])
    await edit_message_in_place(callback.message, text, parse_mode="Markdown", reply_markup=kb, user_id=callback.from_user.id)
    await callback.answer()

@dp.callback_query(F.data == "admin_stats")
async def admin_stats(callback):
    if not is_admin(callback.from_user.id):
        await callback.answer("Доступ запрещён!", show_alert=True)
        return
    total_searches, total_users = db.get_search_stats()
    all_users = db.get_all_users()
    text = f"📊 *СТАТИСТИКА*\n\n👤 Пользователей: {len(all_users)}\n🔍 Всего поисков: {total_searches}\n📈 Уникальных: {total_users}\n"
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="⬅️ Назад", callback_data="admin_panel")]])
    await edit_message_in_place(callback.message, text, parse_mode="Markdown", reply_markup=kb, user_id=callback.from_user.id)
    await callback.answer()

@dp.callback_query(F.data == "admin_user_profile")
async def admin_user_profile(callback, state):
    if not is_admin(callback.from_user.id):
        await callback.answer("Доступ запрещён!", show_alert=True)
        return
    await state.set_state(AdminStates.waiting_admin_input)
    await state.update_data(admin_action="user_profile")
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="⬅️ Назад", callback_data="admin_panel")]])
    await edit_message_in_place(callback.message, "👤 *Профиль пользователя*\n\nВведите ID пользователя:", parse_mode="Markdown", reply_markup=kb)
    await callback.answer()

@dp.message(AdminStates.waiting_admin_input)
async def admin_input_handler(message, state):
    uid = message.from_user.id
    async def form_error(text):
        await edit_tracked_message(uid, text, reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="⬅️ Назад", callback_data="admin_panel")]]), fallback_message=message)
    if not is_admin(uid):
        await form_error("❌ Доступ запрещён!")
        await state.clear()
        return
    data = await state.get_data()
    action = data.get("admin_action")
    text = (message.text or "").strip()
    if text.lower() in ["/cancel", "отмена", "назад"]:
        await state.clear()
        await return_to_admin_panel(message, "❌ Операция отменена")
        return
    try:
        notice = None
        if action in ("give", "take"):
            parts = text.split()
            if len(parts) < 2:
                vn = "ДНИ" if data.get("admin_grant_type") == "subscription" else "КОЛИЧЕСТВО"
                await form_error(f"❌ Неверный формат. Используйте: ID {vn}")
                return
            target_id, amount = int(parts[0]), int(parts[1])
            if amount <= 0:
                await form_error("❌ Количество должно быть больше 0")
                return
            user = db.get_user(target_id)
            if not user:
                await form_error(f"❌ Пользователь с ID {target_id} не найден")
                return
            if action == "take" and user[3] < amount:
                await form_error(f"❌ Недостаточно запросов (доступно: {user[3]})")
                return
            if action == "take":
                if not db.update_balance(target_id, -amount, False):
                    await form_error("❌ Не удалось изменить баланс")
                    return
                notice = f"✅ -{amount} обычных запросов у пользователя {target_id}"
            else:
                gt = data.get("admin_grant_type", "standard")
                if gt == "standard":
                    success = db.update_balance(target_id, amount, False)
                    reward_text = f"{amount} обычных запросов"
                elif gt == "premium":
                    success = db.update_balance(target_id, amount, True)
                    reward_text = f"{amount} премиум-запросов"
                elif gt == "subscription":
                    success = db.update_subscription(target_id, "premium", amount)
                    reward_text = f"PREMIUM-подписка на {amount} дней"
                else:
                    await form_error("❌ Неизвестный тип начисления")
                    return
                if not success:
                    await form_error("❌ Не удалось выдать награду")
                    return
                notice = f"✅ Пользователю {target_id} выдано: {reward_text}"
        elif action == "give_admin":
            target_id = int(text)
            if not db.get_user(target_id):
                await form_error(f"❌ Пользователь с ID {target_id} не найден")
                return
            notice = f"✅ Пользователь {target_id} назначен администратором!" if db.set_admin(target_id, 1) else "❌ Ошибка при назначении администратора"
        elif action == "ban":
            target_id = int(text)
            user = db.get_user(target_id)
            if not user:
                await form_error(f"❌ Пользователь с ID {target_id} не найден")
                return
            if target_id in ADMIN_IDS or user[7] == 1:
                await form_error("❌ Нельзя забанить владельца или администратора")
                return
            if db.set_banned(target_id, 1):
                if user[3]: db.update_balance(target_id, -int(user[3]), False)
                notice = f"🚫 Пользователь {target_id} забанен"
            else:
                notice = "❌ Ошибка при бане"
        elif action == "unban":
            target_id = int(text)
            if not db.get_user(target_id):
                await form_error(f"❌ Пользователь с ID {target_id} не найден")
                return
            notice = f"🔓 Пользователь {target_id} разбанен" if db.set_banned(target_id, 0) else "❌ Ошибка при разбане"
        elif action == "user_profile":
            target_id = int(text)
            target = db.get_user(target_id)
            if not target:
                await form_error(f"❌ Пользователь с ID {target_id} не найден")
                return
            role = "👑 Владелец" if target_id in ADMIN_IDS else "⚙️ Админ" if target[7] == 1 else "👤 Пользователь"
            sub_type, sub_until = db.get_subscription_status(target_id)
            notice = f"👤 Профиль {target_id}\n\n🆔 ID: {target[0]}\n👤 Имя: {target[2] or 'N/A'}\n👑 Статус: {role}\n📊 Запросов: {target[3] or 0}\n⭐ Премиум: {target[4] or 0}\n🎫 Подписка: {sub_type.upper() if sub_type != 'none' else 'Нет'}\n🚫 Бан: {'Да' if target[8] == 1 else 'Нет'}\n📅 Регистрация: {target[9] or 'N/A'}"
        else:
            await form_error("❌ Неизвестное действие админ-панели")
            await state.clear()
            return
        await state.clear()
        await return_to_admin_panel(message, notice)
    except ValueError:
        await form_error("❌ Введите корректное число")
    except Exception as e:
        logger.error(f"Admin input error: {e}")
        await form_error(f"❌ Ошибка: {str(e)}")
        await state.clear()

@dp.callback_query(F.data == "admin_create_promo")
async def admin_create_promo(callback, state):
    if not is_admin(callback.from_user.id):
        await callback.answer("Доступ запрещён!", show_alert=True)
        return
    await state.set_state(AdminStates.waiting_promo_code_name)
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="⬅️ Назад", callback_data="admin_panel")]])
    await edit_message_in_place(callback.message, "🎟 *Создание промокода*\n\nВведите название промокода (латиница, до 20 символов):\n\nПример: `TESTPROMO`", parse_mode="Markdown", reply_markup=kb)
    await callback.answer()

@dp.message(AdminStates.waiting_promo_code_name)
async def admin_promo_code_name(message, state):
    uid = message.from_user.id
    if not is_admin(message.from_user.id):
        await edit_tracked_message(uid, "❌ Доступ запрещён!", fallback_message=message)
        await state.clear()
        return
    mt = (message.text or "").strip()
    if mt.lower() in ["/cancel", "отмена", "назад"]:
        await state.clear()
        await return_to_admin_panel(message, "❌ Создание промокода отменено")
        return
    promo_code = mt.upper()
    if not re.fullmatch(r"[A-Z0-9]{1,20}", promo_code):
        await edit_tracked_message(uid, "❌ Название должно быть от 1 до 20 символов (латиница и цифры)", reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="⬅️ Назад", callback_data="admin_panel")]]), fallback_message=message)
        return
    conn = sqlite3.connect(DATABASE_PATH)
    c = conn.cursor()
    c.execute("SELECT id FROM promo_codes WHERE upper(code) = ?", (promo_code,))
    if c.fetchone():
        conn.close()
        await edit_tracked_message(uid, f"❌ Промокод {promo_code} уже существует", reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="⬅️ Назад", callback_data="admin_panel")]]), fallback_message=message)
        return
    conn.close()
    await state.update_data(promo_code=promo_code)
    await state.set_state(AdminStates.waiting_promo_type)
    await edit_tracked_message(uid, f"🎟 Промокод: {promo_code}\n\nВыберите награду:", reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🔎 Обычные запросы", callback_data="admin_promo_reward_balance")], [InlineKeyboardButton(text="⭐ Премиум-запросы", callback_data="admin_promo_reward_premium_balance")], [InlineKeyboardButton(text="👑 PREMIUM-подписка", callback_data="admin_promo_reward_subscription")], [InlineKeyboardButton(text="⬅️ Назад", callback_data="admin_panel")]]), fallback_message=message)

@dp.callback_query(F.data.startswith("admin_promo_reward_"))
async def admin_promo_reward_type(callback, state):
    if not is_admin(callback.from_user.id):
        await callback.answer("Доступ запрещён!", show_alert=True)
        return
    if await state.get_state() != AdminStates.waiting_promo_type.state:
        await callback.answer("Создание промокода уже завершено или отменено", show_alert=True)
        return
    rt = callback.data.removeprefix("admin_promo_reward_")
    settings = {"balance": ("обычные запросы", "количество обычных запросов"), "premium_balance": ("премиум-запросы", "количество премиум-запросов"), "subscription": ("PREMIUM-подписка", "срок подписки в днях")}
    if rt not in settings:
        await callback.answer("Неизвестный тип награды", show_alert=True)
        return
    rn, prompt = settings[rt]
    data = await state.get_data()
    promo_code = data.get("promo_code")
    await state.update_data(promo_reward_type=rt, promo_reward_name=rn)
    await state.set_state(AdminStates.waiting_promo_amount)
    await edit_message_in_place(callback.message, f"🎟 Промокод: {promo_code}\n🎁 Награда: {rn}\n\nВведите {prompt} (число):", reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="⬅️ Назад", callback_data="admin_panel")]]), user_id=callback.from_user.id)
    await callback.answer()

@dp.message(AdminStates.waiting_promo_amount)
async def admin_promo_amount(message, state):
    uid = message.from_user.id
    if not is_admin(message.from_user.id):
        await edit_tracked_message(uid, "❌ Доступ запрещён!", fallback_message=message)
        await state.clear()
        return
    mt = (message.text or "").strip()
    if mt.lower() in ["/cancel", "отмена", "назад"]:
        await state.clear()
        await return_to_admin_panel(message, "❌ Создание промокода отменено")
        return
    try:
        amount = int(mt)
        if amount <= 0:
            await edit_tracked_message(uid, "❌ Количество должно быть больше 0", fallback_message=message)
            return
    except:
        await edit_tracked_message(uid, "❌ Введите число", fallback_message=message)
        return
    data = await state.get_data()
    promo_code = data.get("promo_code")
    rt = data.get("promo_reward_type", "balance")
    reward_text = {"balance": f"{amount} обычных запросов", "premium_balance": f"{amount} премиум-запросов", "subscription": f"PREMIUM на {amount} дней"}.get(rt, str(amount))
    await state.update_data(promo_amount=amount)
    await edit_tracked_message(uid, f"🎟 Промокод: {promo_code}\n🎁 {reward_text}\n\nВведите количество активаций (число):", reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="⬅️ Назад", callback_data="admin_panel")]]), fallback_message=message)
    await state.set_state(AdminStates.waiting_promo_max_uses)

@dp.message(AdminStates.waiting_promo_max_uses)
async def admin_promo_max_uses(message, state):
    uid = message.from_user.id
    if not is_admin(message.from_user.id):
        await edit_tracked_message(uid, "❌ Доступ запрещён!", fallback_message=message)
        await state.clear()
        return
    mt = (message.text or "").strip()
    if mt.lower() in ["/cancel", "отмена", "назад"]:
        await state.clear()
        await return_to_admin_panel(message, "❌ Создание промокода отменено")
        return
    try:
        max_uses = int(mt)
        if max_uses <= 0:
            await edit_tracked_message(uid, "❌ Количество активаций должно быть больше 0", fallback_message=message)
            return
    except:
        await edit_tracked_message(uid, "❌ Введите число", fallback_message=message)
        return
    data = await state.get_data()
    promo_code = data.get("promo_code")
    amount = data.get("promo_amount")
    rt = data.get("promo_reward_type", "balance")
    reward_label = {"balance": f"{amount} обычных запросов", "premium_balance": f"{amount} премиум-запросов", "subscription": f"PREMIUM на {amount} дней"}.get(rt, f"{amount} запросов")
    if db.create_promo(promo_code, rt, amount, reward_label, max_uses):
        notice = f"✅ Промокод создан\n\n🎟 Код: {promo_code}\n🎁 Награда: {reward_label}\n🔄 Активаций: {max_uses}\n📅 Срок действия: 7 дней"
    else:
        notice = "❌ Ошибка при создании промокода"
    await state.clear()
    await return_to_admin_panel(message, notice)

@dp.callback_query(F.data == "admin_list_promos")
async def admin_list_promos(callback):
    if not is_admin(callback.from_user.id):
        await callback.answer("Доступ запрещён!", show_alert=True)
        return
    promos = db.get_all_promos()
    if not promos:
        text = "📋 Промокоды не созданы"
    else:
        text = "📋 *Список промокодов:*\n\n"
        for p in promos[:20]:
            status = "✅" if len(p) > 9 and p[9] == 1 else "❌"
            used = f"{p[6]}/{p[5]}"
            text += f"{status} `{p[1]}` → {p[4]} [{used}]\n"
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="⬅️ Назад", callback_data="admin_panel")]])
    await edit_message_in_place(callback.message, text, parse_mode="Markdown", reply_markup=kb, user_id=callback.from_user.id)
    await callback.answer()

@dp.callback_query(F.data == "admin_broadcast")
async def admin_broadcast(callback, state):
    if not is_admin(callback.from_user.id):
        await callback.answer("Доступ запрещён!", show_alert=True)
        return
    await state.set_state(AdminStates.waiting_broadcast_text)
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="⬅️ Отмена", callback_data="admin_panel")]])
    await edit_message_in_place(callback.message, "📢 *Рассылка*\n\nВведите текст сообщения:\n\nДля отмены введите /cancel", parse_mode="Markdown", reply_markup=kb)
    await callback.answer()

@dp.message(AdminStates.waiting_broadcast_text)
async def admin_broadcast_process(message, state):
    uid = message.from_user.id
    if not is_admin(message.from_user.id):
        await edit_tracked_message(uid, "❌ Доступ запрещён!", fallback_message=message)
        await state.clear()
        return
    if message.text and message.text.lower() == "/cancel":
        await state.clear()
        await return_to_admin_panel(message, "❌ Рассылка отменена")
        return
    if not message.text or not message.text.strip():
        await edit_tracked_message(uid, "❌ Текст не может быть пустым", reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="⬅️ Отмена", callback_data="admin_panel")]]), fallback_message=message)
        return
    users = db.get_all_users()
    if not users:
        await state.clear()
        await return_to_admin_panel(message, "❌ Нет пользователей для рассылки")
        return
    text = message.text.strip()
    await edit_tracked_message(uid, f"📤 Отправляю рассылку {len(users)} пользователям...")
    sent, blocked = 0, 0
    async def _send(uid2):
        nonlocal sent, blocked
        try:
            await bot.send_message(uid2, text)
            sent += 1
        except:
            blocked += 1
    sem = asyncio.Semaphore(10)
    async def _send_limited(uid2):
        async with sem:
            await _send(uid2)
    await asyncio.gather(*[_send_limited(u[0]) for u in users])
    await state.clear()
    await return_to_admin_panel(message, f"✅ Рассылка завершена!\n\n📤 Отправлено: {sent}\n🚫 Не доставлено: {blocked}\n👥 Всего: {len(users)}")

async def main():
    logger.info("FISH OSINT Bot starting...")
    if not BOT_TOKEN:
        logger.error("Token not configured!")
        return
    try:
        logger.info("Bot started successfully!")
        await dp.start_polling(bot)
    except Exception as e:
        logger.error(f"Error: {e}")
        raise
    finally:
        await bot.session.close()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Bot stopped")
    except Exception as e:
        logger.error(f"Critical error: {e}")
        sys.exit(1)