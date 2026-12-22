import type { BankTransaction } from '../types/financial'

// A Pluggy envia as categorias em inglês. O que não estiver aqui aparece como veio.
const labels: Record<string, string> = {
  'Automotive': 'Automóvel',
  'Bank fees': 'Tarifas bancárias',
  'Bookstore': 'Livraria',
  'Cashback': 'Cashback',
  'Cinema, theater and concerts': 'Cinema, teatro e shows',
  'Clothing': 'Roupas',
  'Digital services': 'Serviços digitais',
  'Eating out': 'Restaurantes',
  'Education': 'Educação',
  'Electronics': 'Eletrônicos',
  'Food and drinks': 'Alimentos e bebidas',
  'Food delivery': 'Delivery',
  'Gambling': 'Apostas',
  'Gas stations': 'Combustível',
  'Groceries': 'Supermercado',
  'Healthcare': 'Saúde',
  'Hospital clinics and labs': 'Hospitais e laboratórios',
  'Housing': 'Moradia',
  'Interests charged': 'Juros cobrados',
  'Internet': 'Internet',
  'Investments': 'Investimentos',
  'Office supplies': 'Material de escritório',
  'Parking': 'Estacionamento',
  'Pharmacy': 'Farmácia',
  'Proceeds interests and dividends': 'Rendimentos e dividendos',
  'Same person transfer': 'Transferência entre suas contas', // o backend usa este nome em internal_transfers.py
  'Services': 'Serviços',
  'Shopping': 'Compras',
  'Tax on financial operations': 'IOF',
  'Telecommunications': 'Telefonia',
  'Salary': 'Salário',
  'Transfer - Internal': 'Transferência interna',
  'Transfer - PIX': 'Pix',
  'Transfers': 'Transferências',
  'Transportation': 'Transporte',
  'Travel': 'Viagem',
  'Vehicle maintenance': 'Manutenção do veículo',
  'Water': 'Água',
}

export const knownCategories = Object.values(labels)

export const categoryLabel = (category: string) => labels[category.trim()] || category.trim() || 'Sem categoria'

/** A categoria escolhida por você vale mais que a enviada pelo banco. */
export const transactionCategory = (transaction: BankTransaction) => transaction.custom_category || categoryLabel(transaction.category || '')
