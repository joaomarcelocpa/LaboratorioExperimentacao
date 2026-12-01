package labexp.aceitacao;

import java.util.Collections;
import java.util.HashSet;
import java.util.List;
import java.util.Set;
import java.util.UUID;
import java.util.concurrent.Callable;
import java.util.concurrent.ExecutionException;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import org.junit.jupiter.api.AfterEach;

public abstract class Base {

    public static final String BASE_URL = System.getenv().getOrDefault("BASE_URL", "http://localhost:8080");
    public static final String FUTURO = "2099-12-01T15:00:00Z";
    public static final String PASSADO = "2020-01-01T00:00:00Z";

    /** Carga e limpeza sempre como gestor: o papel padrao pode ser restrito (P6). */
    protected final ApiClient api = ApiClient.comPapel(BASE_URL, "gestor");

    private final Set<String> responsaveis = Collections.synchronizedSet(new HashSet<>());

    protected String responsavelUnico() {
        String r = "r-" + UUID.randomUUID();
        responsaveis.add(r);
        return r;
    }

    protected String tituloUnico(String prefixo) {
        return prefixo + "-" + UUID.randomUUID();
    }

    /** Carga em paralelo pelos endpoints existentes, conforme o contrato de execucao. */
    protected static <T> List<T> emParalelo(List<Callable<T>> tarefas) {
        ExecutorService pool = Executors.newFixedThreadPool(8);
        try {
            List<Future<T>> futuros = pool.invokeAll(tarefas);
            return futuros.stream().map(f -> {
                try {
                    return f.get();
                } catch (InterruptedException | ExecutionException e) {
                    throw new IllegalStateException(e);
                }
            }).toList();
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            throw new IllegalStateException(e);
        } finally {
            pool.shutdown();
        }
    }

    /**
     * Quantas tarefas de um responsavel existem, mesmo com a listagem paginada. Pede a lista filtrada por
     * {@code responsavel}; se a resposta declara um total (cabecalho X-Total-Count e afins, ou campo de total) e
     * todos os itens recebidos sao do responsavel (o filtro foi aplicado), usa o total; senao conta os itens
     * recebidos que sao dele. O pedido de P2 nao fixa a paginacao: este e o jeito de nao depender dela.
     */
    protected static long contarDoResponsavel(ApiClient cliente, String responsavel) {
        var r = cliente.get("/tarefas?responsavel=" + java.net.URLEncoder.encode(responsavel, java.nio.charset.StandardCharsets.UTF_8));
        var itens = Json.itens(r.json());
        long doResp = itens.stream().filter(t -> t.get("responsavel").asText().equals(responsavel)).count();
        Long total = r.totalDeclarado();
        if (total == null && r.json().isObject()) {
            var campo = Json.campo(r.json(), "total", "totalElements", "totalItens", "count");
            if (campo.isPresent() && campo.get().isIntegralNumber()) {
                total = campo.get().asLong();
            }
        }
        boolean filtroAplicado = doResp == itens.size();
        return total != null && filtroAplicado ? Math.max(total, doResp) : doResp;
    }

    protected long contarDoResponsavel(String responsavel) {
        return contarDoResponsavel(api, responsavel);
    }

    /** Apaga todas as tarefas visiveis, pagina por pagina (a listagem pode ser paginada). */
    protected void esvaziarBase() {
        for (int rodada = 0; rodada < 500; rodada++) {
            var itens = Json.itens(api.listar().json());
            if (itens.isEmpty()) {
                return;
            }
            List<Callable<Integer>> exclusoes = new java.util.ArrayList<>();
            for (var t : itens) {
                String id = t.get("id").asText();
                exclusoes.add(() -> api.excluir(id).status());
            }
            emParalelo(exclusoes);
        }
    }

    @AfterEach
    void limpar() {
        for (String responsavel : List.copyOf(responsaveis)) {
            for (int rodada = 0; rodada < 500; rodada++) {
                var r = api.get("/tarefas?responsavel=" + java.net.URLEncoder.encode(responsavel, java.nio.charset.StandardCharsets.UTF_8));
                List<Callable<Integer>> exclusoes = new java.util.ArrayList<>();
                for (var t : Json.itens(r.json())) {
                    if (t.get("responsavel").asText().equals(responsavel)) {
                        String id = t.get("id").asText();
                        exclusoes.add(() -> api.excluir(id).status());
                    }
                }
                if (exclusoes.isEmpty()) {
                    break;
                }
                emParalelo(exclusoes);
            }
        }
    }
}
