// mcp_server.py and the app's message building (core/cli_chat.py) for the browser.
const text = t => [{type:'text', text:t}];
const str = d => ({description:d, type:'string'});
const TOOLS = [
  {name:'read_doc_contents', description:'Read the contents of a document and return it as a string.', inputSchema:{type:'object', properties:{doc_id:str('Id of the document to read')}, required:['doc_id']}},
  {name:'edit_document', description:'Edit a document by replacing a string in the documents content with a new string', inputSchema:{type:'object', properties:{doc_id:str('Id of the document that will be edited'), old_str:str('The text to replace. Must match exactly, including whitespace'), new_str:str('The new text to insert in place of the old text')}, required:['doc_id','old_str','new_str']}}];
const PROMPTS = {
  format:d => `
    Your goal is to reformat a document to be written with markdown syntax.

    The id of the document you need to reformat is:
    <document_id>
    ${d}
    </document_id>

    Add in headers, bullet points, tables, etc as necessary. Feel free to add in extra text, but don't change the meaning of the report.
    Use the 'edit_document' tool to edit the document. After the document has been edited, respond with the final version of the doc. Don't explain your changes.
    `,
  summarize:d => `
    Your goal is to summarize a document.

    The id of the document you need to summarize is:
    <document_id>
    ${d}
    </document_id>

    Use the 'read_doc_contents' tool to read the document, then respond with a short, plain summary of its key points.
    Only include information that is in the document. Don't edit the document.
    `};

export class Server {
  docs = {
    'deposition.md':'This deposition covers the testimony of Angela Smith, P.E.',
    'report.pdf':'The report details the state of a 20m condenser tower.',
    'financials.docx':"These financials outline the project's budget and expenditures.",
    'outlook.pdf':'This document presents the projected future performance of the system.',
    'plan.md':"The plan outlines the steps for the project's implementation.",
    'spec.txt':'These specifications define the technical requirements for the equipment.'};

  tool(name, a) {
    if (!(a.doc_id in this.docs)) throw new Error(`Doc with id ${a.doc_id} not found`);
    if (name === 'read_doc_contents') return this.docs[a.doc_id];
    if (!a.old_str || !this.docs[a.doc_id].includes(a.old_str)) throw new Error(`Text to replace was not found in ${a.doc_id}`);
    this.docs[a.doc_id] = this.docs[a.doc_id].replaceAll(a.old_str, () => a.new_str);
    return `Edited ${a.doc_id}`;
  }
  handle({id, method, params = {}}) {
    const ok = result => ({jsonrpc:'2.0', id, result}), fail = (code, message) => ({jsonrpc:'2.0', id, error:{code, message}});
    if (method === 'tools/list') return ok({tools:TOOLS});
    if (method === 'tools/call') {
      try { return ok({content:text(this.tool(params.name, params.arguments)), isError:false}); }
      catch (e) { return ok({content:text(`Error executing tool ${params.name}: ${e.message}`), isError:true}); }
    }
    if (method === 'resources/read') {
      if (params.uri === 'docs://documents') return ok({contents:[{uri:params.uri, mimeType:'application/json', text:JSON.stringify(Object.keys(this.docs))}]});
      const d = params.uri.replace('docs://documents/', '');
      return d in this.docs ? ok({contents:[{uri:params.uri, mimeType:'text/plain', text:this.docs[d]}]}) : fail(0, `Error reading resource: Doc with id ${d} not found`);
    }
    if (method === 'prompts/get') return params.name in PROMPTS ? ok({messages:[{role:'user', content:{type:'text', text:PROMPTS[params.name](params.arguments.doc_id)}}]}) : fail(0, `Unknown prompt: ${params.name}`);
    return fail(-32601, 'Method not found');
  }
}

/** What the app sends to Claude for a user message. `call` sends one MCP request and returns its result. */
export function buildPrompt(q, call) {
  if (q.startsWith('/')) {
    const [cmd, doc] = q.split(/\s+/);
    if (!doc) throw new Error(`Usage: ${cmd} <document>`);
    const r = call('prompts/get', {name:cmd.slice(1), arguments:{doc_id:doc}});
    if (r.error) throw new Error(r.error.message);
    return r.messages[0].content.text;
  }
  const mentions = q.split(/\s+/).filter(w => w.startsWith('@')).map(w => w.slice(1).replace(/[.,;:!?)"']+$/, ''));
  const ids = JSON.parse(call('resources/read', {uri:'docs://documents'}).contents[0].text);
  const added = ids.filter(d => mentions.includes(d)).map(d => `\n<document id="${d}">\n${call('resources/read', {uri:'docs://documents/' + d}).contents[0].text}\n</document>\n`).join('');
  return `
        The user has a question:
        <query>
        ${q}
        </query>

        The following context may be useful in answering their question:
        <context>
        ${added}
        </context>

        Note the user's query might contain references to documents like "@report.docx". The "@" is only
        included as a way of mentioning the doc. The actual name of the document would be "report.docx".
        If the document content is included in this prompt, you don't need to use an additional tool to read the document.
        Answer the user's question directly and concisely. Start with the exact information they need. 
        Don't refer to or mention the provided context in any way - just use it to inform your answer.
        `;
}
