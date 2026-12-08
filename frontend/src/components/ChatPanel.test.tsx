import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { ChatPanel } from "./ChatPanel";

type Props = Parameters<typeof ChatPanel>[0];

function setup(props: Partial<Props> = {}) {
  const onSend = props.onSend ?? vi.fn().mockResolvedValue(true);
  const view = render(
    <ChatPanel messages={[]} busy={false} error={null} {...props} onSend={onSend} />,
  );
  const input = screen.getByPlaceholderText("Digite uma mensagem") as HTMLTextAreaElement;
  const button = screen.getByRole("button", { name: "Enviar" }) as HTMLButtonElement;
  return { input, button, onSend, view };
}

describe("ChatPanel", () => {
  it("Enter envia o texto sem espaços nas pontas e limpa o campo", async () => {
    const { input, onSend } = setup();
    fireEvent.change(input, { target: { value: "  oi  " } });
    fireEvent.keyDown(input, { key: "Enter" });
    await waitFor(() => expect(onSend).toHaveBeenCalledWith("oi"));
    await waitFor(() => expect(input.value).toBe(""));
  });

  it("Shift+Enter não envia", () => {
    const { input, onSend } = setup();
    fireEvent.change(input, { target: { value: "oi" } });
    fireEvent.keyDown(input, { key: "Enter", shiftKey: true });
    expect(onSend).not.toHaveBeenCalled();
  });

  it("devolve o texto ao campo quando o envio falha", async () => {
    const { input, onSend } = setup({ onSend: vi.fn().mockResolvedValue(false) });
    fireEvent.change(input, { target: { value: "oi" } });
    fireEvent.keyDown(input, { key: "Enter" });
    await waitFor(() => expect(onSend).toHaveBeenCalled());
    await waitFor(() => expect(input.value).toBe("oi"));
  });

  it("desabilita o botão com campo vazio ou ocupado", () => {
    const { input, button, view } = setup();
    expect(button.disabled).toBe(true);
    fireEvent.change(input, { target: { value: "oi" } });
    expect(button.disabled).toBe(false);
    view.rerender(<ChatPanel messages={[]} busy={true} error={null} onSend={vi.fn()} />);
    expect(button.disabled).toBe(true);
  });

  it("exibe mensagens e erro", () => {
    setup({
      messages: [
        { role: "user", content: "oi" },
        { role: "assistant", content: "Olá" },
      ],
      error: "Falha de teste",
    });
    expect(screen.getByText("oi")).toBeTruthy();
    expect(screen.getByText("Olá")).toBeTruthy();
    expect(screen.getByText("Falha de teste")).toBeTruthy();
  });

  it("exibe o estado vazio e o indicador de processamento", () => {
    const { view } = setup();
    expect(screen.getByText("Aguardando instruções, senhor.")).toBeTruthy();
    view.rerender(<ChatPanel messages={[]} busy={true} error={null} onSend={vi.fn()} />);
    expect(screen.getByText("Processando…")).toBeTruthy();
  });
});