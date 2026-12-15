import sqlite3
c=sqlite3.connect('jobs.db')
q="select count(*),count(distinct company) from jobs where requirement like '%具体岗位、批次与截止时间请点击%'"
print('generic entries',c.execute(q).fetchone())
for r in c.execute("select company,job_id,title,apply_url from jobs where requirement like '%具体岗位、批次与截止时间请点击%' order by company"):
 print('|'.join(map(str,r)))