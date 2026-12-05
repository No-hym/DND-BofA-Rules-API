// One-time import of the supplied Russian class reference notes into catalog records.
// Re-running overwrites generated catalog entries. Use --force deliberately.
import fs from "node:fs";
import path from "node:path";

const root = path.resolve(import.meta.dirname, "..");
if(!process.argv.includes("--force"))throw Error("This import overwrites generated catalog records; pass --force to rerun.");
const desktop = process.env.BOFA_REFERENCE_DIR || "C:/Users/k1tam/OneDrive/Desktop/днд";
const configs = {
  fighter: ["fighter-reference.md", 1, [5,6,7,8,9,10,11,12,13,14,15],
    ["champion","battle_master","eldritch_knight","psi_warrior","banneret","arcane_archer","sorrow_knight","cavalier","samurai","echo_knight","rune_knight"]],
  barbarian: ["Barbarian_2024_reference.md", 3, Array.from({length:11},(_,i)=>`5.${i+1}`),
    ["path_berserker","path_wild_heart","path_world_tree","path_zealot","path_spiritual_guardian","path_battlerager","path_storm_herald","path_beast","path_wild_magic","path_giant","path_elements"]],
  bard: ["Bard_DnD_2024.md", 3, Array.from({length:10},(_,i)=>`7.${i+1}`),
    ["college_dance","college_glamour","college_lore","college_valor","college_swords","college_whispers","college_creation","college_eloquence","college_moon","college_spirits"]],
  cleric: ["Жрец — предметная документация.md", 4, [...Array.from({length:9},(_,i)=>`7.${i+1}`),...Array.from({length:7},(_,i)=>`8.${i+1}`)],
    ["life_domain","light_domain","trickery_domain","war_domain","knowledge_domain","grave_domain","arcana_domain","discipline_domain","shadow_domain","death_domain","forge_domain","nature_domain","order_domain","peace_domain","tempest_domain","twilight_domain"]],
  druid: ["Druid_rules_reference.md", 3, [6,7,8,9,10,11,12,13],
    ["circle_land","circle_moon","circle_sea","circle_stars","circle_dreams","circle_shepherd","circle_spores","circle_wildfire"]],
  monk: ["Monk_DnD_2024.md", 4, [...Array.from({length:5},(_,i)=>`9.${i+1}`),...Array.from({length:6},(_,i)=>`10.${i+1}`)],
    ["warrior_open_hand","warrior_mercy","warrior_shadow","warrior_elements","warrior_mystic_arts","way_astral_self","way_ascendant_dragon","way_drunken_master","way_kensei","way_long_death","way_sun_soul"]],
  paladin: ["Paladin_DnD_2024.md", 4, Array.from({length:12},(_,i)=>`6.${i+1}`),
    ["oath_devotion","oath_glory","oath_ancients","oath_vengeance","oath_crown","oath_conquest","oath_redemption","oath_watchers","oathbreaker","oath_noble_genies","oath_holy","oath_ebon_blade"]],
  ranger: ["Ranger_2024_правила.md", 3, Array.from({length:10},(_,i)=>`7.${i+1}`),
    ["beast_master","hunter","fey_wanderer","gloom_stalker","winter_walker","hollow_warden","horizon_walker","monster_slayer","swarmkeeper","drakewarden"]],
  rogue: ["Rogue_rules_2024.md", 4, Array.from({length:10},(_,i)=>`7.${i+1}`),
    ["thief","assassin","arcane_trickster","soulknife","inquisitive","mastermind","scout","swashbuckler","scion_of_the_three","phantom"]],
  sorcerer: ["Sorcerer_2024_правила.md", 3, Array.from({length:9},(_,i)=>`7.${i+1}`),
    ["aberrant_sorcery","clockwork_sorcery","draconic_sorcery","wild_magic_sorcery","divine_soul","storm_sorcery","lunar_sorcery","spellfire_sorcery","shadow_sorcery"]],
  warlock: ["Warlock_DnD_2024.md", 4, Array.from({length:10},(_,i)=>`8.${i+1}`),
    ["archfey","celestial","fiend","great_old_one","undead","vestige","fathomless","genie","hexblade","undying"]],
  wizard: ["Wizard_DnD_2024.md", 3, Array.from({length:13},(_,i)=>`6.${i+1}`),
    ["abjurer","diviner","evoker","illusionist","bladesinger","conjurer","enchanter","necromancer","transmuter","war_magic","chronurgy_magic","graviturgy_magic","order_of_scribes"]],
  artificer: ["Изобретатель — предметная документация D&D.md", 4, Array.from({length:6},(_,i)=>`7.${i+1}`),
    ["alchemist","armorer","artillerist","battle_smith","cartographer","reanimator"]]
};
const read = (kind,id) => JSON.parse(fs.readFileSync(path.join(root,"catalog",kind,id+".json"),"utf8"));
const write = (kind,id,obj) => fs.writeFileSync(path.join(root,"catalog",kind,id+".json"),JSON.stringify(obj,null,2)+"\n");
const simplify = text => text.replace(/\[[^\]]+\]\([^)]*\)/g,m=>m.slice(1,m.indexOf("]"))).replace(/\*\*/g,"").replace(/\r/g,"").trim();
const slug = name => name.toLowerCase().normalize("NFKD").replace(/[’']/g,"").replace(/[^a-z0-9]+/g,"_").replace(/^_|_$/g,"");
const levelIn = text => {
  const m = text.match(/(?:^|[\s(])(?:F|L|УВ|УБ|ПУ|УП)\s*(\d{1,2})(?!\d)/i)
    || text.match(/[—–-]\s*(\d{1,2})(?=\s|[;.)]|$)/)
    || text.match(/\(\s*(\d{1,2})(?=\s|[;.)])/)
    || text.match(/^(\d{1,2})\.\s/);
  return m ? +m[1] : null;
};
const splitName = raw => {
  let t=raw.replace(/^\d+(?:\.\d+)*\.?\s*/,"").replace(/^(?:F|L|УВ|УБ|ПУ|УП)\s*\d+(?:\/\d+)*\s*[—–-]\s*/i,"").replace(/\*\*/g,"");
  t=t.replace(/\s*[—–-]\s*(?:F|L|УВ|УБ|ПУ|УП)?\s*\d+.*$/i,"").replace(/\s*\(\d+\s*[;,)][^)]*\)?\s*$/,"").replace(/[.:]\s*$/,"");
  const slash=t.match(/^(.+?)\s+[\/—–]\s+([A-Za-z][A-Za-z ’'’-]+?)(?:\s*\(|$)/);
  const paren=t.match(/^(.+?)\s*\(([A-Za-z][A-Za-z ’'’-]+)\)/);
  if(slash)return {ru:slash[1].trim(),en:slash[2].trim()};
  if(paren)return {ru:paren[1].trim(),en:paren[2].trim()};
  return {ru:t.trim(),en:""};
};
const headings = doc => [...doc.matchAll(/^(#{1,5})\s+(.+)$/gm)].map(m=>({at:m.index,end:m.index+m[0].length,depth:m[1].length,title:m[2],num:m[2].match(/^(\d+(?:\.\d+)*)(?:\.)?\s/)?.[1]}));
function section(doc,all,num){
  const i=all.findIndex(h=>h.num===String(num));
  if(i<0)throw Error(`Missing section ${num}`);
  const h=all[i];let j=i+1;
  while(j<all.length&&all[j].depth>h.depth)j++;
  return {title:h.title,body:doc.slice(h.end,j<all.length?all[j].at:doc.length)};
}
function chunks(section,mode){
  const body=section.body,lines=body.split("\n"),out=[];
  let current=null,seenExplicit=false;
  const flush=()=>{if(current){current.text=simplify(current.lines.join("\n")).slice(0,4500);delete current.lines;out.push(current)}};
  for(const line of lines){
    const h=line.match(/^(#{2,5})\s+(.+)$/);
    const b=line.match(/^(?:[-*]\s+)?\*\*([^*\n]{5,180})\*\*(.*)$/);
    let title=null,level=null,bodyLine="";
    if(h){title=h[2];level=levelIn(title)}
    if(!h&&b){title=b[1];level=levelIn(title);bodyLine=b[2]}
    if(title&&/^(?:архив|legacy|исторические)/i.test(title)){flush();current=null;continue}
    if(title&&level&&level<=20&&level>=1){
      flush();current={title,level,lines:bodyLine?[bodyLine]:[]};
      seenExplicit=true;
    }else if(h&&title&&h[1].length>=4&&!level&&!seenExplicit&&/\([A-Za-z][^)]{3,}\)|[—–/]\s*[A-Za-z]/.test(title)){
      flush();current={title,level:3,lines:[]};
    }else if(current)current.lines.push(line);
  }
  flush();
  return out;
}
function baseChunks(section,classId){
  if(classId==="fighter"){
    const start=section.body.indexOf("### 1.2.");
    const end=section.body.indexOf("### 1.3.",start);
    return chunks({body:section.body.slice(start,end)},"base");
  }
  const body=section.body;
  const hs=headings(body).filter(h=>h.num&&h.num.split(".").length===2);
  const result=[];
  for(let i=0;i<hs.length;i++){
    const h=hs[i],end=i+1<hs.length?hs[i+1].at:body.length;
    const part=body.slice(h.end,end);
    const n=levelIn(h.title)||levelIn(part.slice(0,450));
    if(!n||n>20)continue;
    result.push({title:h.title,level:n,text:simplify(part).slice(0,4500)});
  }
  const nested=headings(body).filter(h=>h.depth>=3&&h.num?.split(".").length!==2);
  for(let i=0;i<nested.length;i++){
    const h=nested[i],n=levelIn(h.title);
    if(!n||n>20)continue;
    const end=i+1<nested.length?nested[i+1].at:body.length;
    const title=h.title.replace(/^\d+(?:\.\d+)*\.?\s*/,"");
    if(/^(?:архив|каталог|полный список|улучшенный хитрый удар)/i.test(title))continue;
    result.push({title,level:n,text:simplify(body.slice(h.end,end)).slice(0,3000)});
  }
  return result;
}
function activation(text,title){
  const lead=(title+" "+text.slice(0,380)).toLowerCase();
  if(/(?:реакци(?:я|ей|ю)|\br:|\breaction\b)/i.test(lead))return "reaction";
  if(/(?:бонусн(?:ое|ым|ого) действи(?:е|ем|я)|\bбд\b|\bba\b|bonus action)/i.test(lead))return "bonus_action";
  if(/(?:действи(?:е|ем) магия|магическ(?:ое|им) действи(?:е|ем)|(?:^|[. :;])действи(?:е|ем)[,:; ]|\baction\b)/i.test(lead))return "action";
  if(/(?:активация:|тип:\s*активн|событийн|триггер:)/i.test(lead))return "triggered";
  return null;
}
let counts={features:0,actions:0,subclasses:0,classes:0,resources:0},warnings=[];
const resourceSpecs={
  fighter:[["second_wind","Второе дыхание","Second Wind",2,[[4,3],[10,4]],["short_rest","long_rest"]],["action_surge","Всплеск действий","Action Surge",1,[[17,2]],["short_rest","long_rest"]],["indomitable","Несгибаемый","Indomitable",1,[[13,2],[17,3]],["long_rest"]]],
  barbarian:[["rage","Ярость","Rage",2,[[3,3],[6,4],[12,5],[17,6]],["short_rest","long_rest"]]],
  bard:[["bardic_inspiration","Вдохновение барда","Bardic Inspiration","max(1, модификатор Харизмы)",[],["long_rest","short_rest"]]],
  cleric:[["channel_divinity","Божественный канал","Channel Divinity",2,[[6,3],[18,4]],["short_rest","long_rest"]]],
  druid:[["wild_shape","Дикий облик","Wild Shape",2,[[6,3],[17,4]],["short_rest","long_rest"]]],
  monk:[["monks_focus","Очки концентрации","Focus Points","уровень монаха",[],["short_rest","long_rest"]]],
  paladin:[["lay_on_hands","Наложение рук","Lay on Hands","5 × уровень паладина",[],["long_rest"]],["channel_divinity","Божественный канал","Channel Divinity",2,[[11,3]],["short_rest","long_rest"]]],
  ranger:[["favored_enemy","Бесплатная Метка охотника","Favored Enemy free uses",2,[[5,3],[9,4],[13,5],[17,6]],["long_rest"]],["tireless","Неутомимость","Tireless","max(1, модификатор Мудрости)",[],["long_rest"]],["natures_veil","Покров природы","Nature's Veil","max(1, модификатор Мудрости)",[],["long_rest"]]],
  rogue:[["stroke_of_luck","Удачный случай","Stroke of Luck",1,[],["short_rest","long_rest"]]],
  sorcerer:[["sorcery_points","Очки чародейства","Sorcery Points","уровень чародея",[],["long_rest"]],["innate_sorcery","Врождённое чародейство","Innate Sorcery",2,[],["long_rest"]]],
  warlock:[["pact_slots","Ячейки Магии договора","Pact Magic slots",1,[[2,2],[11,3],[17,4]],["short_rest","long_rest"]],["magical_cunning","Магическая хитрость","Magical Cunning",1,[],["long_rest"]]],
  wizard:[["arcane_recovery","Магическое восстановление","Arcane Recovery",1,[],["long_rest"]]],
  artificer:[["tinkers_magic","Магия жестянщика","Tinker's Magic","max(1, модификатор Интеллекта)",[],["long_rest"]],["flash_of_genius","Проблеск гениальности","Flash of Genius","max(1, модификатор Интеллекта)",[],["long_rest"]]]
};
function addFeature(owner,entry,level,source,used){
  let names=splitName(entry.title);
  if(!names.en){
    const english=entry.title.match(/[A-Za-z][A-Za-z ’'’-]{3,}/g);
    names.en=english?.sort((a,b)=>b.length-a.length)[0]?.trim()||names.ru;
  }
  if(owner==="subclass.oath_ebon_blade"&&names.en===names.ru&&names.ru.startsWith("Заклинания"))names.en="Ebon Blade Spells";
  const base=owner==="subclass.oath_ebon_blade"&&names.en==="Ebon Blade Spells"?"level_3":slug(names.en)||`level_${level}`;
  let stem=`${owner.split(".")[1]}_${base}`,id=`feature.${stem}`,n=2;
  while(used.has(id)){id=`feature.${stem}_${n++}`}
  used.add(id);
  const act=activation(entry.text,entry.title);
  const feature={id,name:names,description:{ru:entry.text||`Способность ${names.ru} на уровне ${level}.`,en:`${names.en}. Mechanics are documented in ${source}.`},source,
    owner_type:owner.split(".")[0],owner_id:owner,feature_type:act?"active":"passive",automation_mode:"manual"};
  if(act){
    const action={id:`action.${id.slice(8)}`,name:names,description:feature.description,source,feature_id:id,activation_type:act,automation_mode:"manual"};
    write("actions",action.id.slice(7),action);counts.actions++;
  }
  write("features",id.slice(8),feature);counts.features++;
  return {id,actionId:act?`action.${id.slice(8)}`:null};
}
for(const [classId,[filename,baseNum,subNums,subIds]] of Object.entries(configs)){
  const doc=fs.readFileSync(path.join(desktop,filename),"utf8"),all=headings(doc);
  const klass=read("classes",classId),used=new Set();
  const abilities={strength:"str",dexterity:"dex",constitution:"con",intelligence:"int",wisdom:"wis",charisma:"cha"};
  klass.primary_abilities=klass.primary_abilities.map(x=>abilities[x]||x);
  for(const prof of klass.creation?.saving_throw_proficiencies||[])prof.id=abilities[prof.id]||prof.id;
  for(const req of klass.multiclassing?.requirements||[])req.target=abilities[req.target]||req.target;
  if(klass.spellcasting){
    klass.spellcasting.ability=abilities[klass.spellcasting.ability]||klass.spellcasting.ability;
    klass.spellcasting.casting_system=klass.spellcasting.casting_system==="pact_slots"?"pact":"standard";
    if(klass.spellcasting.caster_progression==="half_round_up")klass.spellcasting.caster_progression="half";
    const modes={known_and_prepared:"prepared",spellbook_prepared:"spellbook"};
    klass.spellcasting.preparation_mode=modes[klass.spellcasting.preparation_mode]||klass.spellcasting.preparation_mode;
  }
  klass.automation_mode="manual";
  const b=baseChunks(section(doc,all,baseNum),classId);
  klass.feature_ids=[];klass.action_ids=[];
  for(const row of klass.progression){delete row.feature_grants;delete row.action_grants}
  for(const entry of b){
    const title=entry.title;
    if(/(?:Subclass|Подкласс|Коллегия бардов|Круг друида|Покровитель|Домен жреца|Улучшение характеристик|Повышение характеристик|Ability Score Improvement|Эпический дар|Эпическая черта|Epic Boon)/i.test(title))continue;
    const grant=addFeature(klass.id,entry,entry.level,`${filename}#${baseNum}`,used);
    const row=klass.progression.find(p=>p.level===entry.level);
    if(!row){warnings.push(`${classId}: no level ${entry.level}`);continue}
    row.feature_grants??=[];row.feature_grants.push(grant.id);klass.feature_ids.push(grant.id);
    if(grant.actionId){row.action_grants??=[];row.action_grants.push(grant.actionId);klass.action_ids.push(grant.actionId)}
  }
  // Class progression announces the subclass's own grants at each unlock level.
  const subclassLevels=new Set(read("subclasses",subIds[0]).progression.map(p=>p.class_level));
  for(const row of klass.progression)if(subclassLevels.has(row.level)){
    const note={ru:row.level===klass.subclass_unlock_level?"Выбор подкласса и его способности":"Способности выбранного подкласса",en:row.level===klass.subclass_unlock_level?"Choose a subclass and gain its features":"Features of the chosen subclass"};
    row.feature_upgrades??=[];
    if(!row.feature_upgrades.some(x=>x.ru===note.ru))row.feature_upgrades.push(note);
  }
  klass.subclass_ids=subIds.map(x=>`subclass.${x}`);
  for(let i=0;i<subIds.length;i++){
    const sub=read("subclasses",subIds[i]);
    sub.automation_mode="manual";
    const sourceSection=section(doc,all,subNums[i]);
    const entries=chunks(sourceSection,"subclass");
    const intro=simplify(sourceSection.body.split(/^(?:###|####|\*\*)/m)[0]).slice(0,2500);
    for(const entry of entries)if(/см\. таблицу/i.test(entry.text))entry.text=`${entry.text}\n${intro}`;
    sub.feature_ids=[];sub.action_ids=[];
    for(const row of sub.progression){delete row.feature_grants;delete row.action_grants}
    for(const entry of entries){
      const level=Math.max(3,entry.level);
      const row=sub.progression.find(p=>p.class_level===level);
      if(!row)continue;
      const grant=addFeature(sub.id,entry,level,`${filename}#${subNums[i]}`,used);
      row.feature_grants??=[];row.feature_grants.push(grant.id);sub.feature_ids.push(grant.id);
      if(grant.actionId){row.action_grants??=[];row.action_grants.push(grant.actionId);sub.action_ids.push(grant.actionId)}
    }
    for(const row of sub.progression)if(!row.feature_grants?.length)warnings.push(`${sub.id}: empty level ${row.class_level}`);
    write("subclasses",subIds[i],sub);counts.subclasses++;
  }
  for(const level of subclassLevels){
    const lines=subIds.map(id=>{
      const sub=read("subclasses",id),row=sub.progression.find(x=>x.class_level===level);
      const labels=(row?.feature_grants||[]).map(fid=>read("features",fid.slice(8)).name.ru);
      return `${sub.name.ru}: ${labels.join(", ")}`;
    });
    const id=`feature.${classId}_subclass_level_${level}`;
    const feature={id,name:{ru:`Способности подкласса — уровень ${level}`,en:`Subclass features — level ${level}`},
      description:{ru:`На ${level}-м уровне выбранный подкласс даёт следующие способности:\n${lines.join("\n")}`,
        en:`At level ${level}, gain the features of the chosen subclass. See the subclass progression for the specific features.`},
      source:`${filename}#${subNums[0]}`,owner_type:"class",owner_id:klass.id,feature_type:"passive",automation_mode:"manual"};
    write("features",id.slice(8),feature);counts.features++;
    const row=klass.progression.find(x=>x.level===level);
    row.feature_grants??=[];row.feature_grants.push(id);klass.feature_ids.push(id);
  }
  klass.resource_ids=[];
  for(const [key,ru,en,max,steps,recoveries] of resourceSpecs[classId]||[]){
    const id=`resource.${classId}_${key}`;
    const resource={id,name:{ru,en},description:{ru:`Классовый запас: ${ru}. Максимум: ${max}.`,
      en:`${en} class resource. See the class feature for recovery details.`},
      source:`${filename}#${baseNum}`,owner_id:klass.id,automation_mode:"manual"};
    if(typeof max==="number")resource.max_value=max;
    else resource.max_value_formula={type:"custom",description:{ru:max,en:`See ${en} class feature`}};
    if(steps.length)resource.progression=steps.map(([level,value])=>({level,value}));
    resource.recovery_rules=recoveries.map(trigger=>({trigger,description:{ru:trigger==="short_rest"?"По условиям способности на коротком отдыхе":"По условиям способности на продолжительном отдыхе",
      en:trigger==="short_rest"?"As specified by the feature on a short rest":"As specified by the feature on a long rest"}}));
    write("resources",id.slice(9),resource);counts.resources++;
    klass.resource_ids.push(id);
    const aliases={sorcerer_sorcery_points:"sorcerer_font_of_magic",warlock_pact_slots:"warlock_pact_magic"};
    const featureId=aliases[`${classId}_${key}`]||`${classId}_${key}`;
    if(fs.existsSync(path.join(root,"catalog","features",`${featureId}.json`))){
      const feature=read("features",featureId);
      feature.resource_ids=[id];write("features",featureId,feature);
    }
  }
  write("classes",classId,klass);counts.classes++;
}
console.log(JSON.stringify({counts,warnings},null,2));
