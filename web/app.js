/* Vue 3 application. Framework distribution is local, so no CDN is needed at runtime. */
const {createApp}=Vue;
createApp({
 data(){return {view:'catalog',recipes:[],categories:[],current:null,form:{},filters:{q:'',category_id:'',max_time:'',favorite:false,sort:'newest'},loading:false,saving:false,error:'',formError:'',toast:'',confirmDelete:false,timer:null,requestNumber:0,icons:{1:'☀',2:'◉',3:'♨',4:'❋',5:'♡'},artWords:{1:'доброе утро',2:'время ужина',3:'тепло внутри',4:'свежий взгляд',5:'сладкий момент'}}},
 async mounted(){try{this.categories=await this.api('/api/categories');await this.load()}catch(e){this.error=e.message}},
 methods:{
  async api(url,method='GET',body){const response=await fetch(url,{method,headers:{'Content-Type':'application/json','X-Recipe-Client':'1'},...(body!==undefined?{body:JSON.stringify(body)}:{})});if(response.status===204)return null;const data=await response.json();if(!response.ok)throw new Error(data.error||'Не удалось выполнить запрос.');return data},
  async load(){const requestNumber=++this.requestNumber;this.loading=true;this.error='';const params=new URLSearchParams();for(const [k,v] of Object.entries(this.filters)){if(v!==''&&v!==false)params.set(k,v===true?'1':v)}try{const data=await this.api('/api/recipes?'+params);if(requestNumber===this.requestNumber)this.recipes=data.items}catch(e){if(requestNumber===this.requestNumber)this.error='Не удалось загрузить рецепты. '+e.message}finally{if(requestNumber===this.requestNumber)this.loading=false}},
  search(){clearTimeout(this.timer);this.timer=setTimeout(()=>this.load(),250)},
  resetFilters(){this.filters={q:'',category_id:'',max_time:'',favorite:false,sort:'newest'};this.load()},
  notify(message){this.toast=message;setTimeout(()=>{if(this.toast===message)this.toast=''},3500)},
  async showRecipe(id){try{this.current=await this.api('/api/recipes/'+id);this.view='detail';window.scrollTo(0,0)}catch(e){this.notify(e.message)}},
  async back(){this.view='catalog';this.current=null;await this.load();window.scrollTo(0,0)},
  openForm(recipe){this.form=recipe?{...recipe,ingredientsText:recipe.ingredients.join('\n'),stepsText:recipe.steps.join('\n')}:{title:'',description:'',category_id:1,cook_time:20,servings:2,ingredientsText:'',stepsText:''};this.formError='';this.view='form';window.scrollTo(0,0)},
  cancelForm(){if(this.form.id&&this.current)this.view='detail';else this.back()},
  async save(){this.formError='';this.saving=true;const data={title:this.form.title,description:this.form.description,category_id:this.form.category_id,cook_time:this.form.cook_time,servings:this.form.servings,ingredients:this.form.ingredientsText.split('\n').map(s=>s.trim()).filter(Boolean),steps:this.form.stepsText.split('\n').map(s=>s.trim()).filter(Boolean)};try{this.current=await this.api('/api/recipes'+(this.form.id?'/'+this.form.id:''),this.form.id?'PUT':'POST',data);this.view='detail';this.notify('Рецепт сохранён');window.scrollTo(0,0)}catch(e){this.formError=e.message}finally{this.saving=false}},
  async toggleFavorite(recipe){try{const updated=await this.api('/api/recipes/'+recipe.id+'/favorite','PATCH',{favorite:!recipe.favorite});recipe.favorite=updated.favorite;if(this.view==='catalog'&&this.filters.favorite)await this.load()}catch(e){this.notify(e.message)}},
  async remove(){this.saving=true;try{await this.api('/api/recipes/'+this.current.id,'DELETE');this.confirmDelete=false;this.notify('Рецепт удалён');await this.back()}catch(e){this.notify(e.message)}finally{this.saving=false}}
 }
}).mount('#app');
