"""Tests for the two truck games, without starting them."""
import contextlib
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

APP = Path(__file__).resolve().parents[1]/'app'
sys.path.insert(0,str(APP))
import ets2

LIBRARY = r'D:\SteamLibrary\steamapps\common'


class Process:
    def __init__(self,pid,path):
        self.pid=pid
        self.path=path
        self.info={'name':path.rpartition('\\')[2]}
    def exe(self): return self.path
    def is_running(self): return True


class TruckTests(unittest.TestCase):
    def setUp(self):
        for name,value in (('_game',None),('_playing',''),('_next_search',0.0),('_launch',-10)):
            self.addCleanup(setattr,ets2,name,getattr(ets2,name))
            setattr(ets2,name,value)

    def test_each_game_is_recognized_by_its_folder(self):
        for key,path in (('ets2',r'\Euro Truck Simulator 2\bin\win_x64\eurotrucks2.exe'),
                         ('ats',r'\American Truck Simulator\bin\win_x64\amtrucks.exe')):
            ets2._game,ets2._next_search=None,0.0
            others=[Process(1,r'C:\Windows\explorer.exe'),Process(2,r'C:\Downloads\amtrucks.exe')]
            with patch.object(ets2.psutil,'process_iter',return_value=[*others,Process(3,LIBRARY+path)]), \
                    patch.object(ets2,'foreground',return_value=9), patch.object(ets2,'lights',return_value=0), \
                    patch.object(ets2,'installed',return_value=[key]):
                state=ets2.status()
            self.assertEqual((state['running'],state['game'],ets2._game.pid),(True,key,3))
            window=Mock(GetForegroundWindow=Mock(return_value=9),IsIconic=Mock(return_value=0))
            with patch.object(ets2,'user',window), patch.object(ets2.psutil,'Process',return_value=Process(3,LIBRARY+path)):
                self.assertEqual(ets2.foreground(),9)
            with patch.object(ets2,'user',window), patch.object(ets2.psutil,'Process',return_value=others[1]):
                self.assertIsNone(ets2.foreground())
        ets2._game,ets2._next_search=None,0.0
        with patch.object(ets2.psutil,'process_iter',return_value=others), patch.object(ets2,'installed',return_value=['ets2']):
            state=ets2.status()
        self.assertEqual((state['running'],state['focus'],state['game']),(False,False,''))

    def test_start_buttons_follow_steam(self):
        values={}
        @contextlib.contextmanager
        def key(root,path):
            number=int(path.rpartition('\\')[2])
            if number not in values: raise FileNotFoundError(path)
            yield number
        with patch.object(ets2.winreg,'OpenKey',side_effect=key), \
                patch.object(ets2.winreg,'QueryValueEx',create=True,side_effect=lambda number,name:(values[number],4)):
            self.assertEqual(ets2.installed(),['ets2'])
            values[270880]=1
            self.assertEqual(ets2.installed(),['ats'])
            values[227300]=0
            self.assertEqual(ets2.installed(),['ats'])
            values[227300]=1
            self.assertEqual(ets2.installed(),['ets2','ats'])

    def test_start_opens_the_chosen_game(self):
        running=[]
        with patch.object(ets2.psutil,'process_iter',side_effect=lambda fields:running), \
                patch.object(ets2.os,'startfile',create=True) as start:
            self.assertEqual(ets2.command('start_ats'),'Starting ATS on Steam')
            start.assert_called_once_with('steam://rungameid/270880')
            self.assertEqual(ets2.command('start_ets2'),'Launch already requested')
            ets2._launch=-100
            running.append(Process(5,LIBRARY+r'\Euro Truck Simulator 2\bin\win_x64\eurotrucks2.exe'))
            self.assertEqual(ets2.command('start_ets2'),'Focus ETS2 on the PC')
            start.assert_called_once()
            with self.assertRaises(KeyError):
                ets2.command('start_calc')


if __name__=='__main__':unittest.main()
