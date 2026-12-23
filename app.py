import os, sqlite3, random, time
from flask import Flask, request, jsonify, render_template
import telebot

app = Flask(__name__)
bot = telebot.TeleBot(os.environ.get("BOT_TOKEN"), threaded=False)
