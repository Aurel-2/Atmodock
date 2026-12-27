create table if not exists regions (
    code_insee varchar(10) primary key,
    nom text not null,
    nom_m text,
    cleabs text,
    geom geometry(multipolygon, 4326) not null
)

create table if not exists departements (
    code_insee varchar(10) primary key,
    code_region varchar(10) not null references regions(code_insee) on update cascade on delete restrict,
    nom text not null,
    nom_m text,
    cleabs text,
    geom geometry(multipolygon, 4326) not null
)
