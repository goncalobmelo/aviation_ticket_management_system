\COPY aeroporto(codigo, nome, cidade, pais) FROM 'data/aeroportos.csv' DELIMITER ',' CSV HEADER;
\COPY aviao(no_serie, modelo) FROM 'data/avioes.csv' DELIMITER ',' CSV HEADER;
\COPY assento(lugar, no_serie, prim_classe) FROM 'data/assentos.csv' DELIMITER ',' CSV HEADER;
\COPY voo(no_serie, hora_partida, hora_chegada, partida, chegada) FROM 'data/voos.csv' DELIMITER ',' CSV HEADER;
\COPY venda(nif_cliente, balcao, hora) FROM 'data/vendas.csv' DELIMITER ',' CSV HEADER;
\COPY bilhete(voo_id, codigo_reserva, nome_passegeiro, preco, prim_classe, lugar, no_serie) FROM 'data/bilhetes.csv' DELIMITER ',' CSV HEADER NULL AS 'NULL';