import json, random
from database.DataBase import database
import sqlite3
class Quest:
    def EncodeQuest(self):
        self.writeBoolean(True) # Quests Boolean
        conn = sqlite3.connect('database/Player/plr.db')
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM plrs WHERE lowID=?', (self.player.low_id,))
        user = cursor.fetchone()
        self.player.quests = json.loads(user[29])
        quests = self.player.quests
        questsCount = 0
        for i in quests:
            if i.get("counts", 0) < i.get("win_count", 0):
                questsCount += 1
        
        if questsCount > 0:
            for item in quests:
                if item.get("counts", 0) >= item.get("win_count", 0):
                    continue
                self.writeVint(questsCount)
                self.writeVint(0)
                self.writeVint(0)
                self.writeVint(1) # Mission Type
                self.writeVint(item.get("counts", 0)) # Current Quest Goal
                self.writeVint(item.get("win_count", 0)) # Max Quest Goal
                self.writeVint(item.get("prize", 0)) # Tokens Reward
                self.writeVint(0)
                self.writeVint(0) # Current Level 
                self.writeVint(0) # Max Level
                self.writeVint(0) # Quest Type | 0 = Season Quest, 1 = Daily Quest
                self.writeBoolean(False) # Brawl Pass Exclusive
                self.writeScId(16, item.get("id", 0)) # Brawler ID
                self.writeVint(item.get("GM", 0)) # Gamemode ID
                self.writeVint(0)
        elif questsCount == 0:
            self.writeVint(0)
        conn.close()