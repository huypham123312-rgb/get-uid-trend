import json, base64, random, string
def rnd(n=15): return ''.join(random.choice(string.digits) for _ in range(n))
fb = base64.b64encode(b"feedback:"+rnd().encode()).decode().rstrip('=')

# kieu 1: JSON thuan trong script
blob1 = {"require":[["ScheduledApplyEach",[],{"__bbox":{"result":{"data":{"video":{"id":"9911223344556677","owner":{"id":"100064123456789"}},"owning_profile_id":"100064123456789","post_id":"998877665544"}}}}]]}
# kieu 2: escaped json trong string
blob2 = 'require("ServerJS").handle({"x":"{\\"post_id\\":\\"112233445566\\",\\"owning_profile_id\\":\\"100088877766655\\"}"})'
# kieu 3: object form + feedback_id
blob3 = json.dumps({"a":{"video_id":{"id":"778899001122"},"feedback_id":fb}})

html = f'''<!DOCTYPE html><html><head>
<meta property="og:url" content="https://www.facebook.com/reel/9911223344556677/" />
<meta property="og:title" content="Video c&#039;a Nam &amp; team" />
<link rel="canonical" href="https://www.facebook.com/ABCpage/videos/445566778899/" />
</head><body>
<script>requireLazy(["HasteSupportData"],function(m){{m.handle({json.dumps(blob1)})}});</script>
<script>{blob2}</script>
<script>c.handle({blob3});</script>
</body></html>'''
open("test/fixture1.html","w",encoding="utf-8").write(html)
print("written", len(html), "bytes; feedback:", fb)

# fixture 2: login wall
open("test/loginwall.html","w",encoding="utf-8").write(
  "<!DOCTYPE html><html><head><title>Log in to Facebook</title></head><body><form id='login_form' action='/login'>"
  + "<div>"*400 + "</div>"*400 + "</form></body></html>")
print("loginwall written")
