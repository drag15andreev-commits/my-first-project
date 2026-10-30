import sys
from pathlib import Path
import tempfile
import unittest
import sqlite3
from contextlib import closing
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app import create_app

class ApiTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.path=Path(self.temp.name)/'test.db'
        self.app=create_app(self.path,seed=False)
        self.client=self.app.test_client()
        self.headers={'X-Recipe-Client':'1'}
        self.data=dict(title='Томатный суп',description='Простой суп',category_id=3,cook_time=25,servings=2,ingredients=['Томаты — 500 г','Вода — 300 мл'],steps=['Нарежьте томаты.','Сварите суп.'])
    def tearDown(self): self.temp.cleanup()
    def create(self,data=None): return self.client.post('/api/recipes',json=data or self.data,headers=self.headers)
    def test_01_health(self): self.assertEqual(self.client.get('/api/health').json,{'status':'ok'})
    def test_02_categories(self): self.assertEqual(len(self.client.get('/api/categories').json),5)
    def test_03_empty_catalog(self): self.assertEqual(self.client.get('/api/recipes').json['items'],[])
    def test_04_create(self):
        r=self.create(); self.assertEqual(r.status_code,201); self.assertEqual(r.json['ingredients'],self.data['ingredients'])
    def test_05_read(self):
        i=self.create().json['id']; self.assertEqual(self.client.get(f'/api/recipes/{i}').json['steps'],self.data['steps'])
    def test_06_search_cyrillic(self):
        self.create(); self.assertEqual(self.client.get('/api/recipes?q=ТОМАТНЫЙ').json['total'],1)
    def test_07_search_ingredient(self):
        self.create(); self.assertEqual(self.client.get('/api/recipes?q=вода').json['total'],1)
    def test_08_filter_combination(self):
        self.create(); self.assertEqual(self.client.get('/api/recipes?category_id=3&max_time=30').json['total'],1); self.assertEqual(self.client.get('/api/recipes?category_id=3&max_time=15').json['total'],0)
    def test_09_update(self):
        i=self.create().json['id']; data={**self.data,'title':'Новый рецепт','ingredients':['Вода'],'steps':['Новый шаг']}
        r=self.client.put(f'/api/recipes/{i}',json=data,headers=self.headers); self.assertEqual(r.status_code,200); self.assertEqual(r.json['steps'],['Новый шаг']); self.assertEqual(r.json['ingredients'],['Вода'])
    def test_10_delete_cascade(self):
        i=self.create().json['id']; self.assertEqual(self.client.delete(f'/api/recipes/{i}',headers=self.headers).status_code,204)
        with closing(sqlite3.connect(self.path)) as conn:
            for t in ('recipes','ingredients','steps'): self.assertEqual(conn.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0],0)
    def test_11_missing(self): self.assertEqual(self.client.get('/api/recipes/999').status_code,404)
    def test_12_invalid_title(self): self.assertEqual(self.create({**self.data,'title':' '}).status_code,400)
    def test_13_invalid_numbers(self):
        for k,v in [('cook_time',0),('servings',51),('category_id',9),('servings',True),('cook_time',1.5)]: self.assertEqual(self.create({**self.data,k:v}).status_code,400)
    def test_14_empty_ingredients(self): self.assertEqual(self.create({**self.data,'ingredients':[]}).status_code,400)
    def test_15_blank_step(self): self.assertEqual(self.create({**self.data,'steps':[' ']}).status_code,400)
    def test_16_invalid_json(self): self.assertEqual(self.client.post('/api/recipes',data='{broken',content_type='application/json',headers=self.headers).status_code,400)
    def test_17_favorite(self):
        i=self.create().json['id']; r=self.client.patch(f'/api/recipes/{i}/favorite',json={'favorite':True},headers=self.headers); self.assertTrue(r.json['favorite']); self.assertEqual(self.client.get('/api/recipes?favorite=1').json['total'],1)
    def test_18_persistence(self):
        self.create(); client=create_app(self.path,seed=False).test_client(); self.assertEqual(client.get('/api/recipes').json['total'],1)
    def test_19_injection_is_text(self):
        self.create(); r=self.client.get('/api/recipes',query_string={'q':"' OR 1=1 --"}); self.assertEqual(r.status_code,200); self.assertEqual(r.json['total'],0); self.assertEqual(self.client.get('/api/recipes').json['total'],1)
    def test_20_invalid_update_preserves_data(self):
        i=self.create().json['id']; self.client.put(f'/api/recipes/{i}',json={**self.data,'steps':[]},headers=self.headers); self.assertEqual(self.client.get(f'/api/recipes/{i}').json['steps'],self.data['steps'])
    def test_21_sort(self):
        self.create(); self.create({**self.data,'title':'Быстрый суп','cook_time':10}); rows=self.client.get('/api/recipes?sort=time').json['items']; self.assertEqual([r['cook_time'] for r in rows],[10,25])
    def test_22_cross_origin_guard(self): self.assertEqual(self.client.post('/api/recipes',json=self.data).status_code,403)
    def test_23_filter_validation(self): self.assertEqual(self.client.get('/api/recipes?max_time=abc').status_code,400)
    def test_24_database_integrity(self):
        self.create()
        with closing(sqlite3.connect(self.path)) as c:
            self.assertEqual(c.execute('PRAGMA integrity_check').fetchone()[0],'ok'); self.assertEqual(c.execute('PRAGMA foreign_key_check').fetchall(),[])
    def test_25_no_reseed_after_delete(self):
        path=Path(self.temp.name)/'seeded.db'; client=create_app(path).test_client()
        for row in client.get('/api/recipes').json['items']: client.delete('/api/recipes/'+str(row['id']),headers=self.headers)
        self.assertEqual(create_app(path).test_client().get('/api/recipes').json['total'],0)
    def test_26_wrong_json_type(self): self.assertEqual(self.client.post('/api/recipes',json=['bad'],headers=self.headers).status_code,400)
    def test_27_large_request(self): self.assertEqual(self.create({**self.data,'description':'x'*150000}).status_code,413)
    def test_28_missing_update_and_delete(self):
        self.assertEqual(self.client.put('/api/recipes/999',json=self.data,headers=self.headers).status_code,404)
        self.assertEqual(self.client.delete('/api/recipes/999',headers=self.headers).status_code,404)

if __name__=='__main__': unittest.main(verbosity=2)
