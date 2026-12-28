create table if not exists regions (
    code_insee varchar(10) primary key,
    name varchar(100),
    geom geometry(multipolygon, 4326) not null
);

create table if not exists departments (
    code_insee varchar(10) primary key,
    name varchar(100),
    code_region varchar(10) not null references regions(code_insee) on update cascade on delete restrict,
    geom geometry(multipolygon, 4326) not null
);
