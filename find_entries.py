import sqlite3
c=sqlite3.connect('jobs.db'); c.row_factory=sqlite3.Row
print('stats',c.execute('select count(*),count(distinct company) from jobs').fetchone()[:])
rows=c.execute("select company,count(*) n,min(job_id) id,min(job_type) jt,min(title) title,min(apply_url) url,min(requirement) req from jobs group by company having max(case when title like '%官方%' or requirement like '%入口%' or requirement like '%具体岗位%' then 1 else 0 end)=1 order by company").fetchall()
print('possible entry companies',len(rows))
for r in rows: print('\t'.join(str(x or '') for x in r))