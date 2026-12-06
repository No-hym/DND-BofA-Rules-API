"""Generate source-checked non-magical equipment records.

Prices are intentionally omitted by product decision. Names and game statistics
are transcribed from next.dnd.su / dndvault.ru (2024) and 5e14.dnd.su (2014).
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def loc(ru: str, en: str) -> dict[str, str]:
    return {"ru": ru, "en": en}

def weapon(edition, slug, ru, en, category, wtype, group, dice, sides, damage,
           props=(), versatile=None, mastery=None, hands=1, weight=0, ranges=None):
    value = {
        "id": f"weapon.{edition}.{slug}", "name": loc(ru, en),
        "description": loc(f"Немагическое оружие. Урон: {dice}к{sides}.", f"Nonmagical weapon. Damage: {dice}d{sides}."),
        "source": "next.dnd.su|dndvault.ru" if edition == "2024" else "5e14.dnd.su|dndvault.ru",
        "tags": [f"edition_{edition}", "equipment", "nonmagical"],
        "category": category, "weapon_type": wtype, "weapon_group": group,
        "damage": [{"dice_count": dice, "dice_sides": sides, "damage_type": damage}],
        "properties": list(props), "hands_required": hands, "weight": weight
    }
    if versatile: value["versatile_damage"] = {"dice_count": versatile[0], "dice_sides": versatile[1], "damage_type": damage}
    if mastery: value["mastery"] = mastery
    if ranges: value["range"] = {"normal": ranges[0], "long": ranges[1]}
    return value

W14 = [
 ("club","Дубинка","Club","simple","melee","hammers",1,4,"bludgeoning",("light",),None,None,1,2),
 ("dagger","Кинжал","Dagger","simple","melee","daggers",1,4,"piercing",("finesse","light","thrown"),None,None,1,1,(20,60)),
 ("greatclub","Палица","Greatclub","simple","melee","hammers",1,8,"bludgeoning",("two_handed",),None,None,2,10),
 ("handaxe","Ручной топор","Handaxe","simple","melee","axes",1,6,"slashing",("light","thrown"),None,None,1,2,(20,60)),
 ("javelin","Метательное копьё","Javelin","simple","melee","polearms",1,6,"piercing",("thrown",),None,None,1,2,(30,120)),
 ("light_hammer","Лёгкий молот","Light Hammer","simple","melee","hammers",1,4,"bludgeoning",("light","thrown"),None,None,1,2,(20,60)),
 ("mace","Булава","Mace","simple","melee","hammers",1,6,"bludgeoning",(),None,None,1,4),
 ("quarterstaff","Боевой посох","Quarterstaff","simple","melee","hammers",1,6,"bludgeoning",(),(1,8),None,1,4),
 ("sickle","Серп","Sickle","simple","melee","axes",1,4,"slashing",("light",),None,None,1,2),
 ("spear","Копьё","Spear","simple","melee","polearms",1,6,"piercing",("thrown",),(1,8),None,1,3,(20,60)),
 ("dart","Дротик","Dart","simple","ranged","daggers",1,4,"piercing",("finesse","thrown"),None,None,1,0,(20,60)),
 ("shortbow","Короткий лук","Shortbow","simple","ranged","bows",1,6,"piercing",("ammunition","two_handed"),None,None,2,2,(80,320)),
 ("sling","Праща","Sling","simple","ranged","slings",1,4,"bludgeoning",("ammunition",),None,None,1,0,(30,120)),
 ("battleaxe","Боевой топор","Battleaxe","martial","melee","axes",1,8,"slashing",(),(1,10),None,1,4),
 ("flail","Цеп","Flail","martial","melee","hammers",1,8,"bludgeoning",(),None,None,1,2),
 ("glaive","Глефа","Glaive","martial","melee","polearms",1,10,"slashing",("heavy","reach","two_handed"),None,None,2,6),
 ("greataxe","Секира","Greataxe","martial","melee","axes",1,12,"slashing",("heavy","two_handed"),None,None,2,7),
 ("greatsword","Двуручный меч","Greatsword","martial","melee","swords",2,6,"slashing",("heavy","two_handed"),None,None,2,6),
 ("halberd","Алебарда","Halberd","martial","melee","polearms",1,10,"slashing",("heavy","reach","two_handed"),None,None,2,6),
 ("lance","Кавалерийское копьё","Lance","martial","melee","polearms",1,12,"piercing",("reach",),None,None,1,6),
 ("longsword","Длинный меч","Longsword","martial","melee","swords",1,8,"slashing",(),(1,10),None,1,3),
 ("maul","Молот","Maul","martial","melee","hammers",2,6,"bludgeoning",("heavy","two_handed"),None,None,2,10),
 ("morningstar","Моргенштерн","Morningstar","martial","melee","hammers",1,8,"piercing",(),None,None,1,4),
 ("pike","Пика","Pike","martial","melee","polearms",1,10,"piercing",("heavy","reach","two_handed"),None,None,2,18),
 ("rapier","Рапира","Rapier","martial","melee","swords",1,8,"piercing",("finesse",),None,None,1,2),
 ("scimitar","Скимитар","Scimitar","martial","melee","swords",1,6,"slashing",("finesse","light"),None,None,1,3),
 ("shortsword","Короткий меч","Shortsword","martial","melee","swords",1,6,"piercing",("finesse","light"),None,None,1,2),
 ("trident","Трезубец","Trident","martial","melee","polearms",1,6,"piercing",("thrown",),(1,8),None,1,4,(20,60)),
 ("war_pick","Клевец","War Pick","martial","melee","hammers",1,8,"piercing",(),None,None,1,2),
 ("warhammer","Боевой молот","Warhammer","martial","melee","hammers",1,8,"bludgeoning",(),(1,10),None,1,2),
 ("whip","Кнут","Whip","martial","melee","swords",1,4,"slashing",("finesse","reach"),None,None,1,3),
 ("blowgun","Духовая трубка","Blowgun","martial","ranged","bows",1,1,"piercing",("ammunition","loading"),None,None,1,1,(25,100)),
 ("hand_crossbow","Ручной арбалет","Hand Crossbow","martial","ranged","crossbows",1,6,"piercing",("ammunition","light","loading"),None,None,1,3,(30,120)),
 ("heavy_crossbow","Тяжёлый арбалет","Heavy Crossbow","martial","ranged","crossbows",1,10,"piercing",("ammunition","heavy","loading","two_handed"),None,None,2,18,(100,400)),
 ("longbow","Длинный лук","Longbow","martial","ranged","bows",1,8,"piercing",("ammunition","heavy","two_handed"),None,None,2,2,(150,600)),
 ("net","Сеть","Net","martial","ranged","special",0,1,"bludgeoning",("thrown",),None,None,1,3,(5,15)),
]

W24 = [
 *W14,
 ("musket","Мушкет","Musket","martial","ranged","firearms",1,12,"piercing",("ammunition","loading","two_handed"),None,None,2,10,(40,120)),
 ("pistol","Пистоль","Pistol","martial","ranged","firearms",1,10,"piercing",("ammunition","loading"),None,None,1,3,(30,90)),
]

def emit_weapons():
    for edition, rows in (("2014", W14), ("2024", W24)):
        for row in rows:
            slug, ru, en, cat, wt, group, dice, sides, dtype, props, versatile, mastery, hands, weight, *rest = row
            ranges = rest[0] if rest else None
            item = weapon(edition, slug, ru, en, cat, wt, group, dice, sides, dtype, props, versatile, mastery, hands, weight, ranges)
            if "ammunition" in props: item["ammunition_types"] = ["arrow" if "bow" in slug else "bolt" if "crossbow" in slug else "needle" if slug == "blowgun" else "special"]
            if mastery: item["mastery"] = mastery
            out = ROOT / "catalog" / "weapons" / f"{edition}_{slug}.json"
            out.write_text(json.dumps(item, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

def emit_armor():
    rows = [
      ("padded","Стёганый","Padded", "light",11,"dex",None,True,8), ("leather","Кожаный","Leather","light",11,"dex",None,False,10), ("studded_leather","Проклёпанный кожаный","Studded Leather","light",12,"dex",None,False,13),
      ("hide","Шкурный","Hide","medium",12,"dex",2,False,12), ("chain_shirt","Кольчужная рубаха","Chain Shirt","medium",13,"dex",2,False,20), ("scale_mail","Чешуйчатый","Scale Mail","medium",14,"dex",2,True,45), ("breastplate","Кираса","Breastplate","medium",14,"dex",2,False,20), ("half_plate","Полулаты","Half Plate","medium",15,"dex",2,True,40),
      ("ring_mail","Колечный","Ring Mail","heavy",14,None,None,True,40), ("chain_mail","Кольчужный","Chain Mail","heavy",16,None,None,True,55), ("splint","Наборный","Splint","heavy",17,None,None,True,60), ("plate","Латный","Plate","heavy",18,None,None,True,65),
    ]
    for edition in ("2014","2024"):
      for slug,ru,en,cat,ac,ability,maxmod,stealth,weight in rows:
        item={"id":f"armor.{edition}.{slug}","name":loc(ru,en),"description":loc("Немагический доспех. Базовый КД: "+str(ac)+".","Nonmagical armor. Base AC: "+str(ac)+"."),"source":"next.dnd.su|dndvault.ru" if edition=="2024" else "5e14.dnd.su|dndvault.ru","tags":[f"edition_{edition}","equipment","nonmagical"],"category":cat,"armor_type":"armor","base_ac":ac,"ac_bonus":0,"weight":weight,"stealth_disadvantage":stealth,"hands_required":0}
        if ability: item["ability_modifier"]=ability
        if maxmod is not None: item["max_ability_modifier"]=maxmod
        if cat=="heavy" and slug in ("chain_mail",): item["min_strength"]=13
        if cat=="heavy" and slug in ("splint","plate"): item["min_strength"]=15
        out=ROOT/"catalog"/"armor"/f"{edition}_{slug}.json"; out.write_text(json.dumps(item,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
      shield={"id":f"armor.{edition}.shield","name":loc("Щит","Shield"),"description":loc("Немагический щит. Даёт бонус +2 к КД.","Nonmagical shield. Grants a +2 bonus to AC."),"source":"next.dnd.su|dndvault.ru" if edition=="2024" else "5e14.dnd.su|dndvault.ru","tags":[f"edition_{edition}","equipment","nonmagical"],"category":"shield","armor_type":"shield","base_ac":None,"ac_bonus":2,"weight":6,"hands_required":1}
      (ROOT/"catalog"/"armor"/f"{edition}_shield.json").write_text(json.dumps(shield,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")

def emit_ammunition():
    rows=[("arrow","Стрелы","Arrows", "arrow",20,1), ("bolt","Болты","Crossbow Bolts","bolt",20,1.5), ("sling_bullet","Снаряды для пращи","Sling Bullets","sling_bullet",20,1.5), ("needle","Иглы","Blowgun Needles","needle",50,1), ("firearm_bullet","Пули","Firearm Bullets","firearm_bullet",10,2)]
    for edition in ("2014","2024"):
      for slug,ru,en,atype,qty,total_weight in rows:
        item={"id":f"ammunition.{edition}.{slug}","name":loc(ru,en),"description":loc("Боеприпасы для соответствующего оружия.","Ammunition for compatible weapons."),"source":"next.dnd.su|dndvault.ru" if edition=="2024" else "5e14.dnd.su|dndvault.ru","tags":[f"edition_{edition}","equipment","nonmagical"],"ammunition_type":atype,"consumption":{"quantity":1,"trigger":"on_attack"},"weight_per_unit":total_weight/qty,"purchase_quantity":qty,"stackable":True}
        (ROOT/"catalog"/"ammunition"/f"{edition}_{slug}.json").write_text(json.dumps(item,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")

def emit_tools():
    tools=[("artisan","alchemists","Инструменты алхимика","Alchemist’s Supplies","intelligence",2),("artisan","brewers","Инструменты пивовара","Brewer’s Supplies","intelligence",9),("artisan","calligraphers","Инструменты каллиграфа","Calligrapher’s Supplies","dexterity",5),("artisan","carpenters","Инструменты плотника","Carpenter’s Tools","strength",6),("artisan","cartographers","Инструменты картографа","Cartographer’s Tools","wisdom",6),("artisan","cobblers","Инструменты сапожника","Cobbler’s Tools","dexterity",5),("artisan","cooks","Инструменты повара","Cook’s Utensils","wisdom",8),("artisan","glassblowers","Инструменты стеклодува","Glassblower’s Tools","intelligence",5),("artisan","jewelers","Инструменты ювелира","Jeweler’s Tools","intelligence",2),("artisan","leatherworkers","Инструменты кожевника","Leatherworker’s Tools","dexterity",5),("artisan","masons","Инструменты каменщика","Mason’s Tools","strength",8),("artisan","painters","Инструменты художника","Painter’s Supplies","wisdom",5),("artisan","potters","Инструменты гончара","Potter’s Tools","intelligence",3),("artisan","smiths","Инструменты кузнеца","Smith’s Tools","strength",8),("artisan","tinkers","Инструменты ремонтника","Tinker’s Tools","dexterity",10),("artisan","weavers","Инструменты ткача","Weaver’s Tools","dexterity",5),("artisan","woodcarvers","Инструменты резчика по дереву","Woodcarver’s Tools","dexterity",5),("other","disguise_kit","Набор для грима","Disguise Kit","charisma",3),("other","forgery_kit","Набор для фальсификации","Forgery Kit","dexterity",5),("other","herbalism_kit","Набор травника","Herbalism Kit","intelligence",3),("other","navigator_tools","Инструменты навигатора","Navigator’s Tools","wisdom",2),("other","poisoner_kit","Инструменты отравителя","Poisoner’s Kit","intelligence",2),("other","thieves_tools","Воровские инструменты","Thieves’ Tools","dexterity",1)]
    for edition in ("2014","2024"):
      for typ,slug,ru,en,ability,weight in tools:
        item={"id":f"tool.{edition}.{slug}","name":loc(ru,en),"description":loc("Инструмент для специализированных проверок и ремесла.","A tool used for specialized checks and crafting."),"source":"next.dnd.su|dndvault.ru" if edition=="2024" else "5e14.dnd.su|dndvault.ru","tags":[f"edition_{edition}","equipment","tool"],"tool_type":typ,"ability":ability,"weight":weight,"edition":edition}
        (ROOT/"catalog"/"tools"/f"{edition}_{slug}.json").write_text(json.dumps(item,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")

def emit_equipment():
    # Common non-magical adventuring gear. Weight is the standard listed weight;
    # prices are deliberately not represented in this catalog.
    rows=[
      ("acid","Кислота","Acid","special",1),("alchemists_fire","Алхимический огонь","Alchemist’s Fire","special",1),
      ("antitoxin","Противоядие","Antitoxin","special",0),("backpack","Рюкзак","Backpack","container",5),
      ("ball_bearings","Металлические шарики","Ball Bearings","special",2),("barrel","Бочка","Barrel","container",70),
      ("basket","Корзина","Basket","container",2),("bedroll","Спальник","Bedroll","clothing",7),
      ("bell","Колокольчик","Bell","special",0),("blanket","Одеяло","Blanket","clothing",3),
      ("block_and_tackle","Блок и лебёдка","Block and Tackle","special",5),("book","Книга","Book","special",5),
      ("glass_bottle","Стеклянная бутылка","Glass Bottle","container",2),("bucket","Ведро","Bucket","container",2),
      ("caltrops","Калтропы","Caltrops","special",2),("candle","Свеча","Candle","special",0),
      ("crossbow_bolt_case","Футляр для арбалетных болтов","Crossbow Bolt Case","container",1),
      ("map_or_scroll_case","Тубус для карт и свитков","Map or Scroll Case","container",1),
      ("chain","Цепь","Chain","special",10),("chest","Сундук","Chest","container",25),
      ("climbers_kit","Комплект для лазания","Climber’s Kit","special",12),("fine_clothes","Отличная одежда","Fine Clothes","clothing",6),
      ("travelers_clothes","Дорожная одежда","Traveler’s Clothes","clothing",4),("component_pouch","Мешочек с компонентами","Component Pouch","container",2),
      ("costume","Костюм","Costume","clothing",4),("crowbar","Ломик","Crowbar","special",5),
      ("flask","Флакон","Flask","container",1),("grappling_hook","Крюк-кошка","Grappling Hook","special",4),
      ("healers_kit","Комплект целителя","Healer’s Kit","special",3),("holy_water","Святая вода","Holy Water","special",1),
      ("hunting_trap","Охотничий капкан","Hunting Trap","special",25),("ink","Чернила","Ink","special",0),
      ("iron_pot","Железный горшок","Iron Pot","container",10),("iron_spikes","Железные шипы","Iron Spikes","special",5),
      ("ladder","Лестница","Ladder","special",25),("lamp","Лампа","Lamp","special",1),
      ("lantern_hooded","Закрытый фонарь","Hooded Lantern","special",2),("lantern_bullseye","Направленный фонарь","Bullseye Lantern","special",2),
      ("lock","Замок","Lock","special",1),("manacles","Кандалы","Manacles","special",6),
      ("mirror_steel","Зеркало","Mirror","special",0.5),("oil","Масло","Oil","special",1),
      ("paper","Бумага","Paper","special",0),("parchment","Пергамент","Parchment","special",0),
      ("piton","Шлямбур","Piton","special",0.25),("pole","Шест","Pole","special",7),
      ("portable_ram","Портативный таран","Portable Ram","special",35),("rations","Рационы","Rations","special",2),
      ("rope_hempen","Пеньковая верёвка","Hemp Rope","special",10),("rope_silk","Шёлковая верёвка","Silk Rope","special",5),
      ("sack","Мешок","Sack","container",0.5),("tent","Палатка","Tent","special",20),
      ("tinderbox","Трутница","Tinderbox","special",1),("torch","Факел","Torch","special",1),
      ("vial","Флакон","Vial","container",0),("waterskin","Бурдюк","Waterskin","container",5),
      ("whetstone","Точильный камень","Whetstone","special",1),
      ("arcane_focus_crystal","Кристалл","Crystal","focus",1),("arcane_focus_rod","Жезл","Rod","focus",2),
      ("arcane_focus_staff","Посох","Staff","focus",4),("arcane_focus_orb","Сфера","Orb","focus",3),
      ("druidic_focus_mistletoe","Веточка омелы","Mistletoe Sprig","focus",0),("druidic_focus_totem","Тотем","Totem","focus",0),
      ("holy_symbol_amulet","Амулет","Amulet","focus",1),("holy_symbol_reliquary","Реликварий","Reliquary","focus",2),
      ("holy_symbol_emblem","Эмблема","Emblem","focus",0),
      ("explorers_pack","Набор путешественника","Explorer’s Pack","pack",55),("dungeoneers_pack","Набор исследователя подземелий","Dungeoneer’s Pack","pack",55),
      ("burglars_pack","Набор взломщика","Burglar’s Pack","pack",42),("diplomats_pack","Набор дипломата","Diplomat’s Pack","pack",39),
      ("entertainers_pack","Набор артиста","Entertainer’s Pack","pack",58.5),("priests_pack","Набор священника","Priest’s Pack","pack",24),
      ("scholars_pack","Набор учёного","Scholar’s Pack","pack",10),
    ]
    for edition in ("2014","2024"):
      for slug,ru,en,typ,weight in rows:
        if typ == "special":
            typ = "adventuring_gear"
        item={"id":f"equipment.{edition}.{slug}","name":loc(ru,en),"description":loc("Немагическое снаряжение для приключений.","Nonmagical adventuring equipment."),"source":"next.dnd.su|dndvault.ru" if edition=="2024" else "5e14.dnd.su|dndvault.ru","tags":[f"edition_{edition}","equipment","nonmagical"],"equipment_type":typ,"weight":weight,"edition":edition}
        (ROOT/"catalog"/"equipment"/f"{edition}_{slug}.json").write_text(json.dumps(item,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")

def canonicalize_catalog():
    """Keep one 2024-based record and remove duplicate edition variants."""
    for directory in ("weapons", "armor", "ammunition", "tools", "equipment"):
        path = ROOT / "catalog" / directory
        for old in path.glob("2014_*.json"):
            old.unlink()
        for old in path.glob("2024_*.json"):
            data = json.loads(old.read_text(encoding="utf-8"))
            data["id"] = data["id"].replace(".2024.", ".")
            data["tags"] = [tag for tag in data.get("tags", []) if not tag.startswith("edition_")]
            data.pop("edition", None)
            new = path / old.name.replace("2024_", "", 1)
            new.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            old.unlink()

if __name__ == "__main__":
    for directory in ("weapons","armor","ammunition","tools","equipment"):
        (ROOT/"catalog"/directory).mkdir(exist_ok=True)
    emit_weapons(); emit_armor(); emit_ammunition(); emit_tools(); emit_equipment(); canonicalize_catalog()
