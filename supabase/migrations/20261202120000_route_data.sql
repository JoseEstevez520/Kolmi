-- The text of a Route page as data: blocks, exercises and answers, in a JSON document that the
-- reader draws with its own pieces. It lives in the database, not in the repository, and the server
-- hands it over only for a page the person has open.
alter table nodes add column if not exists route_data jsonb;
