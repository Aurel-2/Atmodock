create table if not exists stations (
    id_station varchar(10) primary key,
    id_omm varchar(5),
    name varchar(100) not null,
    altitude smallint not null,
    opened_on date not null,
    pack varchar(10) check (pack in ('RADOME', 'ETENDU')) not null,
    geom geometry(point,4326) not null
);

create index idx_stations_geom on stations using GIST (geom);