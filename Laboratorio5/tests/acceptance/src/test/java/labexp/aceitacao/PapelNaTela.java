package labexp.aceitacao;

import com.microsoft.playwright.Locator;
import com.microsoft.playwright.Page;
import com.microsoft.playwright.options.AriaRole;
import java.util.regex.Pattern;

/**
 * P6 fixa o campo {@code papel-usuario} mas nao diz como o usuario troca de papel na tela.
 * O teste aceita os desenhos comuns: parametro {@code ?papel=}, o proprio campo editavel ou uma lista de opcoes, uma lista
 * de opcoes em OUTRO controle da pagina (o campo de papel pode ser so um texto) ou um botao, opcao ou rotulo com o nome
 * do papel.
 */
public final class PapelNaTela {

    private PapelNaTela() {
    }

    public static String valor(Locator campo) {
        String tag = (String) campo.evaluate("e => e.tagName.toLowerCase()");
        String v = switch (tag) {
            case "input", "textarea", "select" -> campo.inputValue();
            default -> campo.innerText();
        };
        return v.strip().toLowerCase();
    }

    /** O campo pode mostrar so o papel ou um texto com ele ("Papel: gestor"); "colaborador" nao contem "gestor". */
    public static boolean mostra(Locator campo, String papel) {
        String v = valor(campo);
        String outro = papel.equals("gestor") ? "colaborador" : "gestor";
        return v.contains(papel) && !v.contains(outro);
    }

    /** Para testes que nao sao de P6 mas precisam criar/editar pela tela: se o campo de papel existir, vira gestor. */
    public static void comoGestorSeExistir(Page page) {
        if (page.getByTestId("papel-usuario").count() > 0) {
            definir(page, "gestor");
        }
    }

    /** Deixa a tela no papel pedido; falha com mensagem clara se nenhum mecanismo conhecido funcionar. */
    public static void definir(Page page, String papel) {
        if (tentar(page, papel)) {
            return;
        }
        String base = page.url().replaceAll("[?#].*$", "");
        page.navigate(base + "?papel=" + papel);
        if (tentar(page, papel)) {
            return;
        }
        Locator campo = page.getByTestId("papel-usuario");
        String tag = (String) campo.evaluate("e => e.tagName.toLowerCase()");
        try {
            if (tag.equals("select")) {
                campo.selectOption(papel);
            } else if (tag.equals("input") || tag.equals("textarea")) {
                campo.fill(papel);
                campo.press("Enter");
                campo.blur();
            }
        } catch (RuntimeException ignorado) {
            // tenta os outros mecanismos
        }
        if (!tentar(page, papel)) {
            selecionarEmQualquerLista(page, papel);
        }
        if (!tentar(page, papel)) {
            clicarEmControleComONomeDoPapel(page, papel);
        }
        if (!tentar(page, papel)) {
            throw new AssertionError("nao foi possivel colocar a interface no papel '" + papel
                    + "': o texto de P6 nao define como o usuario troca de papel (campo mostra '"
                    + valor(campo) + "')");
        }
    }

    /** O seletor de papel pode ser um controle a parte do campo que mostra o papel ativo. */
    private static void selecionarEmQualquerLista(Page page, String papel) {
        Locator listas = page.locator("select");
        for (int i = 0; i < listas.count(); i++) {
            Locator lista = listas.nth(i);
            Object valor = lista.evaluate(
                    "(s, p) => { const o = [...s.options].find(o => o.value.toLowerCase() === p || o.text.trim().toLowerCase() === p); return o ? o.value : null; }",
                    papel);
            if (valor != null) {
                try {
                    lista.selectOption(String.valueOf(valor));
                    page.waitForTimeout(400);
                    return;
                } catch (RuntimeException ignorado) {
                    // proxima lista
                }
            }
        }
    }

    private static void clicarEmControleComONomeDoPapel(Page page, String papel) {
        Pattern nome = Pattern.compile("^\\s*" + Pattern.quote(papel) + "\\s*$", Pattern.CASE_INSENSITIVE);
        Locator[] candidatos = {
            page.getByRole(AriaRole.BUTTON, new Page.GetByRoleOptions().setName(nome)),
            page.getByRole(AriaRole.RADIO, new Page.GetByRoleOptions().setName(nome)),
            page.getByRole(AriaRole.TAB, new Page.GetByRoleOptions().setName(nome)),
            page.getByRole(AriaRole.LINK, new Page.GetByRoleOptions().setName(nome)),
        };
        for (Locator c : candidatos) {
            try {
                if (c.count() > 0 && c.first().isVisible()) {
                    c.first().click();
                    page.waitForTimeout(400);
                    return;
                }
            } catch (RuntimeException ignorado) {
                // proximo candidato
            }
        }
    }

    private static boolean tentar(Page page, String papel) {
        try {
            Locator campo = page.getByTestId("papel-usuario");
            campo.waitFor(new Locator.WaitForOptions().setTimeout(3000));
            return mostra(campo, papel);
        } catch (RuntimeException e) {
            return false;
        }
    }
}
