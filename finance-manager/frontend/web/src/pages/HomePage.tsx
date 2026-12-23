import { useEffect } from 'react'
import { Link } from 'react-router-dom'
import { useAuth } from '../contexts/AuthContext'
import GrowthChart from './home/GrowthChart'
import LedgerStory from './home/LedgerStory'
import MoneyFlow from './home/MoneyFlow'
import { useSeen } from './home/shared'
import './home/home.css'

const facts = [
  { title: 'Só consulta, nunca movimenta', text: 'O app lê saldos, movimentações e investimentos. Ele não faz Pix, pagamento nem aplicação.' },
  { title: 'Cada pessoa vê só o que é seu', text: 'As contas, os gastos e os investimentos ficam ligados ao seu login.' },
  { title: 'Você decide quando sair', text: 'Desconecte um banco e guarde o histórico, ou remova a conta e apague tudo o que veio dela.' },
  { title: 'Vai junto no celular', text: 'Abra pelo navegador e adicione à tela de início. Ele passa a abrir em tela cheia, como um app.' },
]

function Bars() {
  return <svg className="home-bars" viewBox="0 0 26 26" aria-hidden="true"><rect y="13.6" width="6.8" height="12.4" rx="1.4" /><rect x="9.6" y="6.8" width="6.8" height="19.2" rx="1.4" /><rect x="19.2" width="6.8" height="26" rx="1.4" /></svg>
}

export default function HomePage() {
  const { user } = useAuth()
  const closing = useSeen<HTMLElement>(0.45)

  useEffect(() => {
    const previous = document.title
    document.title = 'Finance Manager: veja para onde vai o seu dinheiro'
    return () => { document.title = previous }
  }, [])

  const mainAction = user
    ? <Link className="home-button" to="/dashboard">Abrir meu painel</Link>
    : <Link className="home-button" to="/cadastro">Criar conta</Link>

  return (
    <div className="home">
      <header className="home-header">
        <Link to="/" className="home-brand"><Bars />Finance Manager</Link>
        <nav aria-label="Principal">
          <a className="home-nav-link" href="#como-funciona">Como funciona</a>
          <a className="home-nav-link" href="#investimentos">Investimentos</a>
          <a className="home-nav-link" href="#seus-dados">Seus dados</a>
          {!user && <Link className="home-login" to="/login">Entrar</Link>}
          {mainAction}
        </nav>
      </header>

      <main>
        <section className="hero">
          <MoneyFlow />
          <div className="hero-copy">
            <h1>Veja para onde vai o seu dinheiro</h1>
            <p>Conecte seus bancos e acompanhe contas, gastos e investimentos em um só lugar.</p>
            <div className="home-actions">{mainAction}{!user && <Link className="home-button is-quiet" to="/login">Já tenho conta</Link>}</div>
          </div>
        </section>

        <LedgerStory />

        <section className="invest" id="investimentos" aria-labelledby="invest-title">
          <div className="invest-copy">
            <h2 id="invest-title">Separe o que rendeu do que você colocou</h2>
            <p>O patrimônio sobe quando você investe mais, mesmo sem render nada. Aqui as duas linhas aparecem lado a lado. Se faltar histórico, importe o extrato da B3 em Excel.</p>
          </div>
          <GrowthChart />
        </section>

        <section className="facts" id="seus-dados" aria-labelledby="facts-title">
          <h2 id="facts-title">Seus dados continuam seus</h2>
          <dl>{facts.map((fact) => <div key={fact.title}><dt>{fact.title}</dt><dd>{fact.text}</dd></div>)}</dl>
        </section>

        <section ref={closing.ref} className={`closing${closing.seen ? ' is-seen' : ''}`}>
          <div>
            <h2>Comece pelo mês que já passou</h2>
            <p>Conecte uma conta e veja quanto entrou, quanto saiu e quanto sobrou.</p>
            <div className="home-actions">{mainAction}</div>
          </div>
          <Bars />
        </section>
      </main>

      <footer className="home-footer"><span>Finance Manager</span><span>Os valores desta página são fictícios.</span></footer>
    </div>
  )
}
