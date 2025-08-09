import sqlite3
c = sqlite3.connect("data/price.db").cursor()
print("US rows:", c.execute("select count(*) from prices where source='US'").fetchone()[0])
print(c.execute("select source,ticker,min(date),max(date),count(*) from prices where source='US' group by ticker").fetchall())
