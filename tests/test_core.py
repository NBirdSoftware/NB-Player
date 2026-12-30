import unittest
import tempfile
import json
import shutil
import subprocess
from pathlib import Path
from nbird.core import clock, validate_interval, clip_command, screen_command, History

class CoreTests(unittest.TestCase):
    def test_clock(self):
        self.assertEqual(clock(3661.9), "01:01:01")
        self.assertEqual(clock(-2), "00:00:00")
    def test_interval(self):
        self.assertEqual(validate_interval(10, 12.5), 2.5)
        for start, end in [(5,5),(2,1),(-1,5),(0,float("inf"))]:
            with self.assertRaises(ValueError): validate_interval(start,end)
    def test_copy(self):
        cmd=clip_command("ffmpeg","input.mkv","output.mkv",1,3)
        self.assertIn("copy",cmd)
        self.assertIn("0:s?",cmd)
        self.assertIn("0:a?",cmd)
        self.assertEqual(cmd[cmd.index("-t")+1],"2.000000")
    def test_super(self):
        cmd=clip_command("ffmpeg","input.mkv","output.mkv",1,3,"Super")
        self.assertIn("libx265",cmd)
        self.assertIn("16",cmd)
    def test_reject_output(self):
        for dest in ["input.mkv","output.mp4"]:
            with self.assertRaises(ValueError): clip_command("ffmpeg","input.mkv",dest,0,1)
    def test_screen(self):
        cmd=screen_command("ffmpeg","capture.mkv","4K",60,"Stereo Mix")
        self.assertIn("gdigrab",cmd)
        self.assertIn("audio=Stereo Mix",cmd)
        self.assertIn("libx264",cmd)
        self.assertIn("-an",screen_command("ffmpeg","capture.mkv","HD",30))
        with self.assertRaises(ValueError): screen_command("ffmpeg","capture.mkv","4K",120)
    def test_history(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"resume.json"
            hist=History(path)
            hist.put("movie.mkv",26,100)
            self.assertEqual(History(path).get("movie.mkv"),26)
            hist.put("movie.mkv",95,100)
            self.assertEqual(History(path).get("movie.mkv"),0)
            path.write_text("invalid",encoding="utf-8")
            self.assertEqual(History(path).get("movie.mkv"),0)

@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg/ffprobe unavailable on PATH")
class FFmpegTests(unittest.TestCase):
    def test_original_export(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); src=root/"sample.mkv"; dst=root/"clip.mkv"
            subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-f","lavfi","-i","testsrc2=size=320x180:rate=25","-f","lavfi","-i","sine=frequency=440:sample_rate=48000","-t","4","-c:v","libx264","-g","25","-c:a","aac",str(src)],check=True,capture_output=True)
            subprocess.run(clip_command("ffmpeg",src,dst,1,3),check=True,capture_output=True)
            def probe(p):
                return json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-show_format","-of","json",str(p)]))
            a,b=probe(src),probe(dst)
            self.assertEqual([(s["codec_name"],s.get("width"),s.get("height")) for s in a["streams"]],[(s["codec_name"],s.get("width"),s.get("height")) for s in b["streams"]])
            self.assertTrue(1.5<float(b["format"]["duration"])<3.5)
            def hashes(p):
                packets=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_packets","-show_data_hash","sha256","-of","json",str(p)]))["packets"]
                return {(x["stream_index"],x["data_hash"]) for x in packets}
            self.assertTrue(hashes(dst))
            self.assertTrue(hashes(dst).issubset(hashes(src)))

    def test_super_export(self):
        with tempfile.TemporaryDirectory() as d:
            src=Path(d)/"sample.mkv"; dst=Path(d)/"super.mkv"
            subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-f","lavfi","-i","testsrc2=size=128x72:rate=10","-t","2","-c:v","libx264",str(src)],check=True,capture_output=True)
            subprocess.run(clip_command("ffmpeg",src,dst,0.2,1.2,"Super"),check=True,capture_output=True)
            codec=subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0","-show_entries","stream=codec_name","-of","default=nw=1:nk=1",str(dst)],text=True).strip()
            self.assertEqual(codec,"hevc")

if __name__=="__main__": unittest.main()
