from datetime import datetime, timezone
import json, subprocess, re, html
from pathlib import Path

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
rows = ['### Recently merged','', '| Pull request | Change | Merged |','| :-- | :-- | --: |']
for url,(date,title) in recent:
    owner,repo,_,num = url.split('/')[-4:]
    safe = html.escape(' '.join(title.split())).replace('|','&#124;')
    safe = re.sub(r'([\x5b\x5d*_~`\\])', lambda m: f'&#{ord(m[0])};', safe)
    rows.append(f'| [{owner}/{repo}#{num}]({url}) | {safe} | {date[:10]} |')
alt = ' · '.join(f'{n:,} {label}' for n,label in zip(values,labels))
svg = ['''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 172" width="960" height="172">
<rect width="960" height="172" rx="18" fill="#101824"/>
<g font-family="DejaVu Sans, sans-serif">
<circle cx="35" cy="31" r="5" fill="#66edc5"/>
<text x="51" y="36" font-size="13" letter-spacing="3" fill="#91f1d3">PUBLIC ACTIVITY</text>''']
for i in range(16):
    svg.append(f'<path d="M570 {i*2-9} Q660 {88-i*4} 760 {11-i*2} T960 {42-i*3}" fill="none" stroke="#54dcbd" opacity=".35"/>')
for i,(n,label) in enumerate(zip(values,labels)):
    x = 30+235*i
    if i:
        svg.append(f'<path d="M{x-26} 67v77" stroke="#304054"/>')
    svg.append(f'<text x="{x}" y="111" font-size="52" font-weight="700" fill="#f0f7ff">{n:,}</text><text x="{x}" y="143" font-size="19" fill="#aec5dc">{label}</text>')
Path('activity.svg').write_text(''.join(svg)+'</g></svg>',encoding='utf8')
path = Path('README.md')
content = path.read_text(encoding='utf8')
def update(start,end,body):
    global content
    a,rest = content.split('<!-- '+start+' -->')
    _,b = rest.split('<!-- /'+end+' -->')
    content = a+'<!-- '+start+' -->\n'+body+'\n<!-- /'+end+' -->'+b
update('activity','activity',f'![{alt}](./activity.svg)')
update('merged','merged','\n'.join(rows))
path.write_text(content,encoding='utf8')
