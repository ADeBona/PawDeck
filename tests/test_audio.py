"""Tests for the audio output switch, without touching the sound settings of the PC."""
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

APP = Path(__file__).resolve().parents[1]/'app'
sys.path.insert(0,str(APP))
import windows_controls as wc


class FakeAudio:
    """Two outputs and the three roles that Windows gives them. Role 2 is for calls."""
    def __init__(self):
        self.names={'a':'Headphones','b':'Speakers'}
        self.roles=['b','b','b']
        self.stuck=False
    def device(self,key):
        return SimpleNamespace(id=key,FriendlyName=self.names[key],GetId=lambda:key)
    def GetSpeakers(self): return self.device(self.roles[1])
    def GetAllDevices(self,flow,state):
        assert (flow,state)==(0,1)
        return [self.device(key) for key in self.names]
    def GetDeviceEnumerator(self):
        return SimpleNamespace(GetDefaultAudioEndpoint=lambda flow,role:self.device(self.roles[role]))
    def SetDefaultDevice(self,key,roles):
        for role in roles:
            if not self.stuck: self.roles[role.value]=key


class AudioTests(unittest.TestCase):
    def setUp(self):
        self.backend=wc.Backend({})
        self.audio=self.backend._audio=FakeAudio()
        self.backend._ready=True

    def test_outputs_are_listed_and_switched(self):
        self.assertEqual(self.backend.outputs(),[{'id':'a','name':'Headphones','on':False},{'id':'b','name':'Speakers','on':True}])
        self.assertIsNone(self.backend.action('output','a'))
        self.assertEqual(self.audio.roles,['a','a','a'])
        self.assertEqual([output['name'] for output in self.backend.outputs() if output['on']],['Headphones'])

    def test_separate_output_for_calls_is_kept(self):
        self.audio.roles=['b','b','a']
        self.audio.names['c']='Screen'
        self.backend.action('output','c')
        self.assertEqual(self.audio.roles,['c','c','a'])

    def test_unknown_or_missing_output_is_refused(self):
        for value in ('c','',None,['a'],'{0.0.0.00000000}.{x}'):
            with self.assertRaisesRegex(RuntimeError,'not connected'):
                self.backend.action('output',value)
        self.assertEqual(self.audio.roles,['b','b','b'])
        self.audio.stuck=True
        with self.assertRaisesRegex(RuntimeError,'did not change'):
            self.backend.action('output','a')


if __name__=='__main__':unittest.main()
