import random
import sqlite3

import discord


class CurrencyRepository:

    """
        Table columns:
        - id (primary key) (unique)
        - balance (numeric)
    """

    def __init__(self):
        self.db_file = "F:/SQLiteStudio/db/ZiBot.db"
        self.connection = None

    def create_connection(self):
        try:
            self.connection = sqlite3.connect(self.db_file)
        except Exception as e:
            print(e)


    def check_id_exists(self, user_id: str):
        self.create_connection()
        cur = self.connection.cursor()
        cur.execute("""SELECT ID FROM Bank WHERE id=?""", [user_id])
        result = cur.fetchone()

        if result:
            return True
        return False


    def get_balance(self, user_id: str):
        self.create_connection()
        cur = self.connection.cursor()
        cur.execute("""SELECT balance FROM Bank WHERE id=?""", [user_id])
        amount = cur.fetchone()

        # Data is formatted like [("data1", "data2",)]
        return amount[0]


    def create_user(self, user_id: str):
        check_result = self.check_id_exists(user_id)

        if not check_result:
            sql = """INSERT INTO Bank VALUES(?,?)"""
            values = (user_id, 0)

            self.create_connection()
            cur = self.connection.cursor()
            cur.execute(sql, values)
            self.connection.commit()


    def __update_balance(self, user_id: str, amount: float):
        self.create_connection()
        cur = self.connection.cursor()
        cur.execute("""UPDATE Bank SET balance=balance+? WHERE id=?""", [amount, user_id])
        self.connection.commit()


    def give_coins(self, msg_data, low=0, high=50, coins_range=False):
        self.create_user(msg_data.author.id)

        if not coins_range:
            amount = high
        else:
            amount = random.randint(low, high)

        self.__update_balance(msg_data.author.id, amount)
        des = msg_data.author.mention + " has been awarded " + str(amount) + " coins!"
        embed = discord.Embed(description=des)

        return embed

    def admin_adjust_coins(self, user_id: str, amount: float):
        self.create_user(user_id)

        self.__update_balance(user_id=user_id, amount=amount)
        des = f"{user_id}'s coins has been adjusted by {amount}"
        embed = discord.Embed(description=des)

        return embed
