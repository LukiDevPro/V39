import os
import json
import requests  # Добавляем импорт
from ipwhois import IPWhois
from Server.Login.LoginOkMessage import LoginOkMessage
from Server.Home.OwnHomeDataMessage import OwnHomeDataMessage
from Server.Login.LoginFailedMessage import LoginFailedMessage
from Utils.Helpers import Helpers
from database.DataBase import DataBase
from Server.Club.MyAllianceMessage import MyAllianceMessage
from Server.Club.AllianceStreamMessage import AllianceStreamMessage
from Server.Friend.FriendListMessage import FriendListMessage
from database.DevMessage import DevMessage
from Utils.Reader import BSMessageReader
from quests import auto_quests

def log_info(*args):
    print('[ИНФО]', *args)


class LoginMessage(BSMessageReader):
    def __init__(self, client, player, initial_bytes):  # Убираем аргумент server
        super().__init__(initial_bytes)
        self.player = player
        self.client = client

    def decode(self):
        self.player.high_id = self.read_int()
        self.player.low_id = self.read_int()
        self.player.token = self.read_string()
        self.major = self.read_int()
        self.minor = self.read_int()
        self.build = self.read_int()

    def process(self):
        # Открытие конфигурационного файла
        with open('config.json', 'r') as config:
            settings = json.load(config)
        
        # Version check - accept all versions for now
        # self.major, self.minor, self.build are read in decode()
        
        # Проверка на бан
        if self.player.low_id in settings['banID']:
            print("banned")
            self.player.err_code = 11
            LoginFailedMessage(self.client, self.player, "Вы заблокированы. Подать аппеляцию можно написав админу - @zoxdev").send()
            return

        if settings['maintenance']:
            self.player.err_code = 10
            LoginFailedMessage(self.client, self.player, "").send()
            return
        
        client_ip = self.client.getpeername()[0]
        
        # Определение региона по IP
        region = self.get_region_by_ip(client_ip)

        # Добавьте регион в объект игрока, если нужно сохранить его
        self.player.Region = region
        
        # Создание нового аккаунта
        if self.player.low_id == 0:
            plrsinfo = "database/Player/plr.db"
            if os.path.exists(plrsinfo):
                self.player.low_id = 2 + len(DataBase.getAll(self))
            else:
                self.player.low_id = 2
            self.player.token = Helpers().randomStringDigits()
            self.player.high_id = 0
            self.player.state = 2  # Skip tutorial
            log_info(f"[DEBUG] Sending LoginOkMessage to new player {self.player.low_id}")
            LoginOkMessage(self.client, self.player).send()
            log_info(f"[DEBUG] Creating account for {self.player.low_id}")
            DataBase.createAccount(self)
            log_info(f"[DEBUG] Sending OwnHomeDataMessage to new player {self.player.low_id}")
            OwnHomeDataMessage(self.client, self.player).send()
            log_info(f"[DEBUG] Generating quests for new player {self.player.low_id}")
            auto_quests.trop(self.player.low_id)
            log_info(f"[DEBUG] New account creation complete for {self.player.low_id}")

        
        # Проверка существующего аккаунта
        if self.player.low_id >= 2:
            self.player.state = 2  # Skip tutorial
            log_info(f"[DEBUG] Sending LoginOkMessage to {self.player.low_id}")
            LoginOkMessage(self.client, self.player).send()
            log_info(f"[DEBUG] Sending OwnHomeDataMessage to {self.player.low_id}")
            OwnHomeDataMessage(self.client, self.player).send()
            try:
                log_info(f"[DEBUG] Sending MyAllianceMessage to {self.player.low_id}")
                MyAllianceMessage(self.client, self.player, self.player.club_low_id).send()
                log_info(f"[DEBUG] Sending AllianceStreamMessage to {self.player.low_id}")
                AllianceStreamMessage(self.client, self.player, self.player.club_low_id, 0).send()
                DataBase.GetmsgCount(self, self.player.club_low_id)
            except Exception as e:
                log_info(f"[ERROR] Alliance messages failed: {e}")
                MyAllianceMessage(self.client, self.player, 0).send()
                AllianceStreamMessage(self.client, self.player, 0, 0).send()
            log_info(f"[DEBUG] Sending FriendListMessage to {self.player.low_id}")
            FriendListMessage(self.client, self.player).send()
            log_info(f"[DEBUG] Sending DevMessage to {self.player.low_id}")
            DevMessage(self.client, self.player).send()
            log_info(f"[DEBUG] Login complete for {self.player.low_id}")
        else:
            self.player.err_code = 8
            LoginFailedMessage(self.client, self.player, "Аккаунт не найден, удалите все данные о игре!").send()
            
    def get_region_by_ip(self, ip_address):
        """Метод для определения региона по IP"""
        try:
            url = f'http://ip-api.com/json/{ip_address}'
            response = requests.get(url)
            data = response.json()
            if data.get('status') == 'fail':
                return 'Unknown'
            return data.get('countryCode', 'Unknown')  # Извлекаем регион
        except requests.exceptions.RequestException as e:
            print(f"Ошибка при получении региона: {e}")
            return 'Unknown'