// Offline Node suites only. Browser smoke files remain explicit opt-in commands.
const fs=require('node:fs'),path=require('node:path'),{spawnSync}=require('node:child_process');
const files=['crt_dashboard','shared'].flatMap(folder=>
  fs.readdirSync(path.join(__dirname,folder)).filter(name=>name.endsWith('.test.cjs'))
    .sort().map(name=>path.join(__dirname,folder,name)));
if(!files.length){console.error('No frontend unit files found.');process.exit(2);}
const result=spawnSync(process.execPath,['--test',...process.argv.slice(2),...files],{
  cwd:path.resolve(__dirname,'../..'),stdio:'inherit',timeout:120000,
});
if(result.error)console.error(result.error.message);
process.exitCode=result.status ?? 1;
