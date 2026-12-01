package labexp.aceitacao.p3;

import static com.microsoft.playwright.assertions.PlaywrightAssertions.assertThat;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import com.microsoft.playwright.Browser;
import com.microsoft.playwright.Locator;
import com.microsoft.playwright.Page;
import com.microsoft.playwright.Playwright;
import java.util.ArrayList;
import java.util.List;
import java.util.UUID;
import labexp.aceitacao.ApiClient;
import labexp.aceitacao.ApiClient.Resposta;
import labexp.aceitacao.Base;
import labexp.aceitacao.Json;
import labexp.aceitacao.PapelNaTela;
import org.junit.jupiter.api.AfterAll;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.Test;

/** P3: isolamento por empresa. Fronteira: HTTP (X-Empresa) e interface (empresa-input). */
class P3EmpresaTest extends Base {

    private static Playwright playwright;
    private static Browser browser;

    private final List<Runnable> limpezas = new ArrayList<>();

    @BeforeAll
    static void abrirNavegador() {
        playwright = Playwright.create();
        browser = playwright.chromium().launch();
    }

    @AfterAll
    static void fecharNavegador() {
        browser.close();
        playwright.close();
    }

    @AfterEach
    void limparEmpresas() {
        limpezas.forEach(Runnable::run);
    }

    private ApiClient empresa(String rotulo) {
        String nome = rotulo + "-" + UUID.randomUUID().toString().substring(0, 8);
        ApiClient c = api.empresa(nome);
        limpezas.add(() -> Json.itens(c.listar().json()).forEach(t -> c.excluir(t.get("id").asText())));
        return c;
    }

    private static long contar(ApiClient c, String responsavel) {
        return Json.itens(c.listar().json()).stream()
                .filter(t -> t.get("responsavel").asText().equals(responsavel)).count();
    }

    @Test
    void empresaBNaoVeTarefasDaEmpresaA() {
        ApiClient a = empresa("A");
        ApiClient b = empresa("B");
        String resp = "p3-" + UUID.randomUUID();
        for (int i = 0; i < 3; i++) {
            assertEquals(201, a.criar("da-A-" + i, resp, FUTURO).status());
        }

        assertEquals(3, contar(a, resp), "a empresa A ve as proprias tarefas");
        Resposta listaB = b.listar();
        assertEquals(200, listaB.status());
        assertEquals(0, contar(b, resp), "a empresa B nao ve tarefas da A");
        assertEquals(0, Json.itens(listaB.json()).size(), "a empresa B e nova: lista vazia");
    }

    @Test
    void empresaBRecebe404AoAcessarTarefaDaEmpresaA() {
        ApiClient a = empresa("A");
        ApiClient b = empresa("B");
        String resp = "p3-" + UUID.randomUUID();
        String id = a.criar("so-da-A", resp, FUTURO).id();

        assertEquals(404, b.consultar(id).status());
        assertEquals(404, b.atualizar(id, "invadida", resp, FUTURO).status());
        assertEquals(404, b.excluir(id).status());

        Resposta intacta = a.consultar(id);
        assertEquals(200, intacta.status(), "a tarefa continua existindo para a dona");
        assertEquals("so-da-A", intacta.json().get("titulo").asText(), "a tentativa de B nao alterou a tarefa");
    }

    @Test
    void tarefasAntigasVisiveisNaEmpresaPadrao() {
        // "antigas" = criadas sem identificar empresa; a empresa padrao e a de quem nao envia o cabecalho
        String resp = responsavelUnico();
        String id = api.criar("antiga", resp, FUTURO).id();
        ApiClient semEmpresa = api;

        assertEquals(1, contar(semEmpresa, resp));
        assertEquals(200, semEmpresa.consultar(id).status());
        ApiClient outra = empresa("X");
        assertEquals(404, outra.consultar(id).status(), "tarefa da empresa padrao nao vaza para outra empresa");
    }

    @Test
    void semCabecalhoFuncionaComoAntes() {
        String resp = responsavelUnico();
        Resposta criada = api.criar("ciclo", resp, FUTURO);
        assertEquals(201, criada.status(), criada.corpo());
        String id = criada.id();
        assertEquals(200, api.atualizar(id, "ciclo 2", resp, FUTURO).status());
        assertEquals(200, api.concluir(id).status());
        assertEquals(200, api.consultar(id).status());
        assertEquals(204, api.excluir(id).status());
        assertEquals(404, api.consultar(id).status());
    }

    @Test
    void interfaceIsolaPorEmpresa() {
        String nomeA = "ui-A-" + UUID.randomUUID().toString().substring(0, 8);
        String nomeB = "ui-B-" + UUID.randomUUID().toString().substring(0, 8);
        limpezas.add(() -> {
            for (String n : List.of(nomeA, nomeB)) {
                ApiClient c = api.empresa(n);
                Json.itens(c.listar().json()).forEach(t -> c.excluir(t.get("id").asText()));
            }
        });
        String resp = "p3ui-" + UUID.randomUUID();
        String titulo = tituloUnico("ui");

        // Um contexto de navegador novo por empresa: o pedido diz que o usuario informa a empresa "ao abrir o
        // sistema", e a tela pode nao deixar trocar de empresa sem abrir de novo (nem guardar a escolha anterior).
        try (Page a = novaTela(nomeA)) {
            a.getByTestId("form-titulo").fill(titulo);
            a.getByTestId("form-responsavel").fill(resp);
            a.getByTestId("form-vencimento").fill("2099-12-01T12:00");
            a.getByTestId("form-salvar").click();
            assertThat(a.getByTestId("tarefa-item").filter(new Locator.FilterOptions().setHasText(resp))).hasCount(1);
        }
        assertEquals(1, contar(api.empresa(nomeA), resp), "a tarefa criada pela tela pertence a empresa informada");
        assertEquals(0, contar(api.empresa(nomeB), resp));

        try (Page b = novaTela(nomeB)) {
            assertThat(b.getByTestId("tarefa-item").filter(new Locator.FilterOptions().setHasText(resp))).hasCount(0);
        }
        try (Page a2 = novaTela(nomeA)) {
            assertThat(a2.getByTestId("tarefa-item").filter(new Locator.FilterOptions().setHasText(resp))).hasCount(1);
        }
    }

    /** Abre o sistema num contexto limpo, informa a empresa e (se houver) confirma. */
    private Page novaTela(String empresa) {
        Page page = browser.newContext().newPage();
        page.onDialog(d -> d.accept());
        page.navigate(BASE_URL);
        PapelNaTela.comoGestorSeExistir(page);
        definirEmpresa(page, empresa);
        return page;
    }

    private static void definirEmpresa(Page page, String nome) {
        Locator campo = page.getByTestId("empresa-input");
        campo.fill(nome);
        campo.press("Enter");
        // o pedido nao diz como a empresa e aplicada: Enter, perda de foco ou um botao de confirmacao
        Locator confirmar = page.getByRole(com.microsoft.playwright.options.AriaRole.BUTTON,
                new Page.GetByRoleOptions().setName(java.util.regex.Pattern.compile("^(entrar|confirmar|aplicar|trocar|usar|continuar|ok)",
                        java.util.regex.Pattern.CASE_INSENSITIVE)));
        if (confirmar.count() > 0 && confirmar.first().isVisible() && confirmar.first().isEnabled()) {
            confirmar.first().click();
        } else if (campo.count() > 0 && campo.isVisible()) {
            campo.blur();
        }
        page.waitForTimeout(500);
    }
}
