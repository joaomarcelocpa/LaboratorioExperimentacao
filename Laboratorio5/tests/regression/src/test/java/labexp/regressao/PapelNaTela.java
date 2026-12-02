package labexp.regressao;

import com.microsoft.playwright.Locator;
import com.microsoft.playwright.Page;
import com.microsoft.playwright.options.AriaRole;
import java.util.regex.Pattern;

/**
 * Desde P6 a tela comeca como colaborador, que nao ve o formulario nem editar/excluir. A regressao precisa do
 * gestor para exercitar os comportamentos anteriores. Antes de P6 nao ha campo de papel e nada muda.
 *
 * <p>O pedido nao diz como o usuario troca de papel. Tenta, em ordem: parametro {@code ?papel=}, o proprio campo
 * (select ou input), qualquer lista de opcoes da pagina que ofereca "gestor" (o campo de papel pode ser so um texto)
 * e um botao, opcao ou aba com esse nome. Sem isso a regressao reprovaria, como "regressao", uma tela que apenas
 * nao sabemos operar.
 */
final class PapelNaTela {

    private PapelNaTela() {
    }

    static void comoGestorSeExistir(Page page) {
        Locator campo = page.getByTestId("papel-usuario");
        if (campo.count() == 0) {
            return;
        }
        if (ehGestor(campo)) {
            return;
        }
        String base = page.url().replaceAll("[?#].*$", "");
        page.navigate(base + "?papel=gestor");
        if (ehGestor(page.getByTestId("papel-usuario"))) {
            return;
        }
        campo = page.getByTestId("papel-usuario");
        String tag = (String) campo.evaluate("e => e.tagName.toLowerCase()");
        try {
            if (tag.equals("select")) {
                campo.selectOption("gestor");
            } else if (tag.equals("input") || tag.equals("textarea")) {
                campo.fill("gestor");
                campo.press("Enter");
            }
        } catch (RuntimeException ignorado) {
            // tenta os outros mecanismos
        }
        if (ehGestor(page.getByTestId("papel-usuario"))) {
            return;
        }
        selecionarEmQualquerLista(page);
        if (ehGestor(page.getByTestId("papel-usuario"))) {
            return;
        }
        clicarEmControleGestor(page);
    }

    private static void selecionarEmQualquerLista(Page page) {
        Locator listas = page.locator("select");
        for (int i = 0; i < listas.count(); i++) {
            Locator lista = listas.nth(i);
            Object valor = lista.evaluate(
                    "s => { const o = [...s.options].find(o => o.value.toLowerCase() === 'gestor' || o.text.trim().toLowerCase() === 'gestor'); return o ? o.value : null; }");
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

    private static void clicarEmControleGestor(Page page) {
        Pattern nome = Pattern.compile("^\\s*gestor\\s*$", Pattern.CASE_INSENSITIVE);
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

    private static boolean ehGestor(Locator campo) {
        try {
            String tag = (String) campo.evaluate("e => e.tagName.toLowerCase()");
            String valor = switch (tag) {
                case "input", "textarea", "select" -> campo.inputValue();
                default -> campo.innerText();
            };
            String v = valor.strip().toLowerCase();
            return v.contains("gestor") && !v.contains("colaborador");
        } catch (RuntimeException e) {
            return false;
        }
    }
}
