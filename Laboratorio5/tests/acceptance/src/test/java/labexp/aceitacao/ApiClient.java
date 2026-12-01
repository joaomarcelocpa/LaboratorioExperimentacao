package labexp.aceitacao;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ObjectNode;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Duration;
import java.util.LinkedHashMap;
import java.util.Map;

/** Cliente HTTP minimo: so o contrato publico dos pedidos, nada da estrutura interna. */
public final class ApiClient {

    private static final ObjectMapper MAPPER = new ObjectMapper();
    private static final HttpClient HTTP = HttpClient.newBuilder().connectTimeout(Duration.ofSeconds(10)).build();

    public record Resposta(int status, String corpo, long milissegundos, Map<String, java.util.List<String>> cabecalhos) {
        /** Primeiro valor do cabecalho (sem diferenciar maiusculas) ou nulo. */
        public String cabecalho(String nome) {
            for (var e : cabecalhos.entrySet()) {
                if (e.getKey() != null && e.getKey().equalsIgnoreCase(nome) && !e.getValue().isEmpty()) {
                    return e.getValue().get(0);
                }
            }
            return null;
        }

        /** Total declarado por uma resposta paginada (cabecalho comum), se houver. */
        public Long totalDeclarado() {
            for (String nome : new String[] {"X-Total-Count", "X-Total", "Total-Count", "X-Total-Items", "X-Total-Elements", "X-Count"}) {
                String v = cabecalho(nome);
                if (v != null && v.strip().matches("\\d+")) {
                    return Long.parseLong(v.strip());
                }
            }
            return null;
        }

        public JsonNode json() {
            try {
                return MAPPER.readTree(corpo);
            } catch (Exception e) {
                throw new IllegalStateException("corpo nao e JSON (status " + status + "): " + corpo, e);
            }
        }

        public String id() {
            return json().get("id").asText();
        }
    }

    private final String base;
    private final String papel;
    private final String empresa;

    private ApiClient(String base, String papel, String empresa) {
        this.base = base;
        this.papel = papel;
        this.empresa = empresa;
    }

    /** Papel nulo significa "sem o cabecalho X-Papel". */
    public static ApiClient comPapel(String base, String papel) {
        return new ApiClient(base, papel, null);
    }

    public ApiClient papel(String novoPapel) {
        return new ApiClient(base, novoPapel, empresa);
    }

    /** Empresa nula significa "sem o cabecalho X-Empresa" (empresa padrao). */
    public ApiClient empresa(String novaEmpresa) {
        return new ApiClient(base, papel, novaEmpresa);
    }

    public Resposta enviar(String metodo, String caminho, String corpo) {
        return enviar(metodo, caminho, corpo, Map.of());
    }

    public Resposta enviar(String metodo, String caminho, String corpo, Map<String, String> cabecalhos) {
        HttpRequest.Builder b = HttpRequest.newBuilder(URI.create(base + caminho)).timeout(Duration.ofSeconds(30));
        Map<String, String> todos = new LinkedHashMap<>();
        if (papel != null) {
            todos.put("X-Papel", papel);
        }
        if (empresa != null) {
            todos.put("X-Empresa", empresa);
        }
        todos.putAll(cabecalhos);
        todos.forEach(b::header);
        if (corpo == null) {
            b.method(metodo, HttpRequest.BodyPublishers.noBody());
        } else {
            b.header("Content-Type", "application/json").method(metodo, HttpRequest.BodyPublishers.ofString(corpo));
        }
        long inicio = System.nanoTime();
        try {
            HttpResponse<String> r = HTTP.send(b.build(), HttpResponse.BodyHandlers.ofString());
            return new Resposta(r.statusCode(), r.body(), (System.nanoTime() - inicio) / 1_000_000, r.headers().map());
        } catch (Exception e) {
            throw new IllegalStateException("falha chamando " + metodo + " " + caminho, e);
        }
    }

    public static String corpo(String titulo, String descricao, String responsavel, String vencimento) {
        ObjectNode n = MAPPER.createObjectNode();
        n.put("titulo", titulo);
        if (descricao != null) {
            n.put("descricao", descricao);
        }
        n.put("responsavel", responsavel);
        if (vencimento != null) {
            n.put("vencimento", vencimento);
        }
        return n.toString();
    }

    public Resposta criar(String titulo, String responsavel, String vencimento) {
        return enviar("POST", "/tarefas", corpo(titulo, null, responsavel, vencimento));
    }

    public Resposta criarComChave(String chave, String titulo, String responsavel, String vencimento) {
        return enviar("POST", "/tarefas", corpo(titulo, null, responsavel, vencimento),
                Map.of("Idempotency-Key", chave));
    }

    public Resposta listar() {
        return enviar("GET", "/tarefas", null);
    }

    public Resposta consultar(String id) {
        return enviar("GET", "/tarefas/" + id, null);
    }

    public Resposta atualizar(String id, String titulo, String responsavel, String vencimento) {
        return enviar("PUT", "/tarefas/" + id, corpo(titulo, null, responsavel, vencimento));
    }

    public Resposta concluir(String id) {
        return enviar("POST", "/tarefas/" + id + "/concluir", null);
    }

    public Resposta excluir(String id) {
        return enviar("DELETE", "/tarefas/" + id, null);
    }

    public Resposta get(String caminho) {
        return enviar("GET", caminho, null);
    }
}
