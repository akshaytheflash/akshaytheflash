from datetime import datetime, timezone
import json, subprocess, re, html
from pathlib import Path
from math import pi, cos, sin

year = datetime.now(timezone.utc).year
def api(*args):
    return json.loads(subprocess.check_output(['gh','api',*args]))

query = """
{
 merged:search(type:ISSUE,query:"is:pr author:akshaytheflash is:public is:merged"){issueCount}
 opened:search(type:ISSUE,query:"is:pr author:akshaytheflash is:public is:open"){issueCount}
 user(login:"akshaytheflash"){contributionsCollection(from:"YEAR-01-01T00:00:00Z"){
 totalCommitContributions totalIssueContributions}}
}
"""
data = api('graphql','-f','query='+query.replace('YEAR',str(year)))['data']
stats = data['user']['contributionsCollection']
values = [data['merged']['issueCount'],data['opened']['issueCount'],stats['totalCommitContributions'],stats['totalIssueContributions']]
labels = ['Merged PRs','Open PRs',f'Commits · {year}',f'Issues · {year}']
# Updated time bounds merge time, so stop once older pages cannot affect the top five.
prs = {}
for page in range(1,11):
    result = api('search/issues?q=is:pr+author:akshaytheflash+is:public+is:merged&sort=updated&order=desc&per_page=100&page='+str(page))
    if result['incomplete_results']:
        raise RuntimeError('Incomplete GitHub search')
    items = result['items']
    for item in items:
        prs[item['html_url']] = (item['pull_request']['merged_at'],item['title'])
    recent = sorted(prs.items(),key=lambda p:p[1][0],reverse=True)[:5]
    if len(items)<100 or (len(recent)==5 and recent[-1][1][0]>=items[-1]['updated_at']):
        break
else:
    raise RuntimeError('Search limit reached')
if len(recent)<min(5,values[0]):
    raise RuntimeError('Missing merged PRs')
rows = ['### Recently merged','']
for url,(date,title) in recent:
    owner,repo,_,num = url.split('/')[-4:]
    safe = html.escape(' '.join(title.split())).replace('|','&#124;')
    safe = re.sub(r'([\x5b\x5d*_~`\\])', lambda m: f'&#{ord(m[0])};', safe)
    day = datetime.fromisoformat(date.replace('Z','+00:00')).strftime('%b %d')
    rows.append(f'[`{repo}#{num}`]({url}) &nbsp; {safe} <sub> · {day}</sub><br>')
alt = 'Akshay Rajhans — Software engineer, New Delhi. ' + ' · '.join(f'{n:,} {label}' for n,label in zip(values,labels))
svg = ['''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 380" width="960" height="380">
<defs>
  <radialGradient id="light" cx="82%" cy="23%" r="59%">
    <stop stop-color="#252528"/><stop offset="1" stop-color="#09090a"/>
  </radialGradient>
  <linearGradient id="silver" x2="0.9" y2="0.4">
    <stop stop-color="#fafafa"/><stop offset="0.5" stop-color="#69696e"/><stop offset="1" stop-color="#ededee"/>
  </linearGradient>
</defs>
<rect width="960" height="380" rx="22" fill="url(#light)"/>
<g font-family="Arial,Helvetica,sans-serif" fill="#fafafa">
<text x="44" y="66" font-family="monospace" font-size="16" letter-spacing="3" fill="#bebec4">NEW DELHI  /  INDIA</text>
<text x="40" y="154" font-size="77" letter-spacing="-4">Akshay<tspan font-family="Georgia,serif" font-style="italic" fill="#dadade" letter-spacing="-3"> Rajhans</tspan></text>
<text x="44" y="207" font-size="25" fill="#c6c6ca">Software engineer · Founder of Resumit AI</text>
<g transform="translate(770 126) scale(.91) rotate(-26)" stroke="url(#silver)" fill="none" stroke-width="1.1">''']
# Rotated elliptical sections form a wireframe sculpture.
for i in range(84):
    t = 2*pi*i/84
    svg.append(f'<ellipse rx="60" ry="26" transform="translate({90*cos(t):.2f} {64*sin(t):.2f}) rotate({270*i/84:.2f})"/>')
svg.append('</g><path d="M42 254H918" stroke="#39393e"/>')
for i,(n,label) in enumerate(zip(values,labels)):
    x = 150+220*i
    if i:
        svg.append(f'<path d="M{x-110} 285v62" stroke="#363639"/>')
    svg.append(f'<text x="{x}" y="313" font-size="44" text-anchor="middle">{n:,}</text><text x="{x}" y="348" font-size="21" text-anchor="middle" fill="#bdbdc4">{label}</text>')
Path('activity.svg').write_text(''.join(svg)+'</g></svg>',encoding='utf8')
path = Path('README.md')
content = path.read_text(encoding='utf8')
def update(start,end,body):
    global content
    a,rest = content.split('<!-- '+start+' -->')
    _,b = rest.split('<!-- /'+end+' -->')
    content = a+'<!-- '+start+' -->\n'+body+'\n<!-- /'+end+' -->'+b
update('activity','activity',f'<img src="./activity.svg" width="100%" alt="{alt}">')
update('merged','merged','\n'.join(rows))
path.write_text(content,encoding='utf8')
